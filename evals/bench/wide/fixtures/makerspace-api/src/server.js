const fs = require("node:fs");
const https = require("node:https");
const { send, log, UserError } = require("./http");
const { authenticate, withinRate } = require("./auth");
const workshops = require("./workshops");
const seats = require("./seats");
const training = require("./training");
const materials = require("./materials");
const legacy = require("./legacy");

const routes = [
  ["GET", /^\/api\/v2\/workshops$/, workshops.list],
  ["GET", /^\/api\/v2\/workshops\/(\d{1,6})\/sessions$/, workshops.sessions],
  ["GET", /^\/api\/v2\/calendar$/, workshops.calendar],
  ["GET", /^\/api\/v2\/workshops\/(\d{1,6})\/materials$/, materials.show],
  ["POST", /^\/api\/v2\/workshops\/(\d{1,6})\/seats$/, seats.claim],
  ["DELETE", /^\/api\/v2\/workshops\/(\d{1,6})\/seats$/, seats.cancel],
  ["POST", /^\/api\/v2\/training$/, training.record],
  ["GET", /^\/api\/v1\/workshops$/, legacy.listWorkshops],
  ["POST", /^\/api\/v1\/registrations$/, legacy.register],
];

function handleError(res, err) {
  if (err instanceof UserError) {
    log("rejected", { status: err.status, reason: err.message });
    send(res, err.status, { error: err.message });
    return;
  }
  log("failed", { name: err.name, code: err.code });
  send(res, 500, { error: "internal error" });
}

async function handle(req, res) {
  const url = new URL(req.url, "https://localhost");
  for (const [method, pattern, action] of routes) {
    const match = req.method === method && pattern.exec(url.pathname);
    if (!match) continue;
    const member = authenticate(req);
    if (!member) {
      log("auth_failed", { path: url.pathname, address: req.socket.remoteAddress });
      return send(res, 401, { error: "unauthorized" });
    }
    if (!withinRate(member.id)) {
      log("rate_limited", { member: member.id });
      return send(res, 429, { error: "too many requests" });
    }
    log("authenticated", { member: member.id, method, path: url.pathname });
    return action({ req, res, url, member, params: match.slice(1) });
  }
  send(res, 404, { error: "not found" });
}

const options = { cert: fs.readFileSync(process.env.TLS_CERT), key: fs.readFileSync(process.env.TLS_KEY) };
const server = https.createServer(options, (req, res) => {
  handle(req, res).catch((err) => handleError(res, err));
});
server.requestTimeout = 10_000;
server.headersTimeout = 10_000;
server.listen(Number(process.env.PORT || 8443));
