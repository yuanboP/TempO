// Departure boards built from a route's itinerary.

function clock(minutes) {
  const m = Math.round(minutes) % (24 * 60);
  const h = Math.floor(m / 60);
  return String(h).padStart(2, "0") + ":" + String(m % 60).padStart(2, "0");
}

export function departureBoard(route, startMinutes, dwellMinutes = 4) {
  const board = [{ stop: route.itinerary[0].from, arrives: clock(startMinutes) }];
  let at = startMinutes;
  for (const row of route.itinerary) {
    at += row.etaMinutes + dwellMinutes;
    board.push({ stop: row.to, arrives: clock(at) });
  }
  return board;
}
