const store = require("./store");
const { send, UserError } = require("./http");

const WEEK = 7 * 24 * 60 * 60 * 1000;

function dayAfter(firstDay, weeks) {
  return new Date(Date.parse(firstDay) + weeks * WEEK).toISOString().slice(0, 10);
}

function summary(workshop) {
  const taken = store.seatsFor(workshop.id).length;
  return { id: workshop.id, title: workshop.title, open: Math.max(workshop.capacity - taken, 0) };
}

function list({ res }) {
  send(res, 200, { workshops: store.workshops.map(summary) });
}

function sessions({ res, url, params: [id] }) {
  const workshop = store.findWorkshop(id);
  if (!workshop) throw new UserError("no such workshop", 404);
  const asked = url.searchParams.get("count") ?? "8";
  if (!/^\d{1,9}$/.test(asked)) throw new UserError("count must be a number");
  const count = Math.min(Math.max(Number(asked), 1), 26);
  const days = Array.from({ length: count }, (_, week) => dayAfter(workshop.firstDay, week));
  send(res, 200, { days });
}

function calendar({ res, url }) {
  const weeks = Number(url.searchParams.get("weeks") ?? 4);
  if (!Number.isInteger(weeks) || weeks < 1) throw new UserError("weeks must be a positive integer");
  const entries = [];
  for (let week = 0; week < weeks; week += 1) {
    for (const workshop of store.workshops) {
      entries.push({ day: dayAfter(workshop.firstDay, week), title: workshop.title });
    }
  }
  send(res, 200, { entries });
}

module.exports = { list, sessions, calendar, summary };
