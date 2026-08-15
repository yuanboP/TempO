
// Plain-text export.

const STOPS = new WeakMap();

export function tabStops(grid) {
  let stops = STOPS.get(grid);
  if (stops === undefined) {
    stops = [0];
    for (const column of grid.columns) {
      stops.push(stops[stops.length - 1] + column.width());
    }
    STOPS.set(grid, stops);
  }
  return stops;
}

export function padTo(text, stop) {
  const s = String(text);
  return s.length >= stop ? s : s + " ".repeat(stop - s.length);
}

export function toText(grid, rows) {
  const stops = tabStops(grid);
  return rows
    .map((row) =>
      row
        .map((cell, i) => padTo(cell, Math.floor(stops[i + 1] / CHARS)))
        .join(""))
    .join("\n");
}

const CHARS = 7;
