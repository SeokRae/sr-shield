const store = require("./store");
const mailer = require("./mailer");
const { send, log, UserError } = require("./http");

async function claim({ res, member, params: [id] }) {
  const workshop = store.findWorkshop(id);
  if (!workshop) throw new UserError("no such workshop", 404);
  const taken = store.seatsFor(workshop.id);
  if (taken.some((seat) => seat.memberId === member.id)) throw new UserError("already registered", 409);
  if (taken.length >= workshop.capacity) throw new UserError("workshop is full", 409);
  await mailer.send(member.email, `${workshop.title} 신청 확인`);
  store.addSeat(workshop.id, member.id);
  log("seat_claimed", { member: member.id, workshop: workshop.id });
  send(res, 201, { workshop: workshop.id });
}

function cancel({ res, member, params: [id] }) {
  if (!store.removeSeat(Number(id), member.id)) throw new UserError("no registration", 404);
  log("seat_cancelled", { member: member.id, workshop: Number(id) });
  send(res, 200, { cancelled: true });
}

module.exports = { claim, cancel };
