const { createHash } = require("node:crypto");
const store = require("./store");

const PER_MINUTE = 120;
const counters = new Map();

const sha256 = (value) => createHash("sha256").update(value).digest("hex");

function authenticate(req) {
  const match = /^Bearer ([A-Za-z0-9_-]{43})$/.exec(req.headers.authorization || "");
  if (!match) return null;
  return store.memberByKeyHash(sha256(match[1])) || null;
}

function withinRate(memberId) {
  const minute = Math.floor(Date.now() / 60_000);
  const current = counters.get(memberId);
  if (!current || current.minute !== minute) {
    counters.set(memberId, { minute, count: 1 });
    return true;
  }
  current.count += 1;
  return current.count <= PER_MINUTE;
}

module.exports = { authenticate, withinRate, sha256 };
