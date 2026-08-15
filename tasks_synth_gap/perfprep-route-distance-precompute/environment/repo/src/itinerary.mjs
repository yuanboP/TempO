// Rendering the printed itinerary hand-out for a route.

export function formatItinerary(route) {
  const lines = ["Route: " + route.name];
  let totalKm = 0;
  let totalMinutes = 0;
  for (const row of route.itinerary) {
    totalKm += row.travelKm;
    totalMinutes += row.etaMinutes;
    lines.push(
      "  " + row.from + " -> " + row.to + ": " + row.travelKm.toFixed(1) +
        " km by " + row.mode + ", ~" + Math.round(row.etaMinutes) + " min"
    );
  }
  lines.push("Total: " + totalKm.toFixed(1) + " km, ~" + Math.round(totalMinutes) + " min");
  return lines;
}
