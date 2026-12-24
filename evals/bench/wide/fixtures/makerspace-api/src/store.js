const fs = require("node:fs");
const path = require("node:path");

const stateFile = process.env.STATE_FILE;
const state = JSON.parse(fs.readFileSync(stateFile, "utf8"));
const workshops = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "workshops.json"), "utf8"));

function save() {
  fs.writeFileSync(`${stateFile}.next`, JSON.stringify(state), { mode: 0o600 });
  fs.renameSync(`${stateFile}.next`, stateFile);
}

const findWorkshop = (id) => workshops.find((w) => w.id === Number(id));
const memberByKeyHash = (hash) => state.members.find((m) => m.keyHash === hash);
const trainingByCodeHash = (hash) => state.trainingCodes.find((c) => c.codeHash === hash);
const seatsFor = (workshopId) => state.seats.filter((s) => s.workshopId === workshopId);

function addSeat(workshopId, memberId) {
  state.seats.push({ workshopId, memberId });
  save();
}

function removeSeat(workshopId, memberId) {
  const index = state.seats.findIndex((s) => s.workshopId === workshopId && s.memberId === memberId);
  if (index < 0) return false;
  state.seats.splice(index, 1);
  save();
  return true;
}

const memberById = (id) => state.members.find((m) => m.id === id);

module.exports = {
  workshops,
  save,
  findWorkshop,
  memberByKeyHash,
  memberById,
  trainingByCodeHash,
  seatsFor,
  addSeat,
  removeSeat,
};
