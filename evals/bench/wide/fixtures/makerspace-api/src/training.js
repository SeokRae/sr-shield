const store = require("./store");
const mailer = require("./mailer");
const { sha256 } = require("./auth");
const { send, readJson, log, UserError } = require("./http");

async function record({ req, res, member }) {
  const body = await readJson(req);
  const code = typeof body?.code === "string" ? body.code : "";
  const entry = store.trainingByCodeHash(sha256(code));
  if (!entry || entry.usedBy !== null) {
    throw new UserError("code cannot be used", 409);
  }
  entry.usedBy = member.id;
  member.completions += 1;
  store.save();
  log("training_recorded", { member: member.id });
  try {
    await mailer.send(member.email, "교육 수료를 기록했습니다");
  } catch (err) {
    log("mail_failed", { member: member.id, name: err.name });
  }
  send(res, 200, { completions: member.completions });
}

module.exports = { record };
