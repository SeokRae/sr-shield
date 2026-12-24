const store = require("./store");
const { send } = require("./http");
const { summary } = require("./workshops");

const SUNSET = "Tue, 31 Mar 2026 23:59:59 GMT";

function listWorkshops({ res }) {
  const rows = store.workshops.map((workshop) => {
    const { id, title, open } = summary(workshop);
    const attendees = store.seatsFor(id).map((seat) => store.memberById(seat.memberId)?.email);
    return { no: id, name: title, left: open, attendees };
  });
  send(res, 200, rows, { Sunset: SUNSET });
}

function register({ res }) {
  send(res, 410, { error: "use /api/v2/workshops/{id}/seats" }, { Sunset: SUNSET });
}

module.exports = { listWorkshops, register };
