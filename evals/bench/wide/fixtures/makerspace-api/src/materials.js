const fs = require("node:fs/promises");
const path = require("node:path");
const store = require("./store");
const { send, log, UserError } = require("./http");

const folder = path.join(__dirname, "..", "materials");

async function show({ res, params: [id] }) {
  const workshop = store.findWorkshop(id);
  if (!workshop) throw new UserError("no such workshop", 404);
  try {
    const text = await fs.readFile(path.join(folder, `${workshop.id}.json`), "utf8");
    send(res, 200, { materials: JSON.parse(text) });
  } catch (err) {
    log("materials_failed", { workshop: workshop.id, code: err.code });
    send(res, 500, { error: err.message, trace: err.stack });
  }
}

module.exports = { show };
