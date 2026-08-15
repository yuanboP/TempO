const UNITS = [
  [1_000_000, "s"],
  [1_000, "ms"],
];

function trim(text) {
  return text.replace(/\.?0+$/, "");
}

export function formatDuration(micros) {
  for (const [scale, unit] of UNITS) {
    if (micros >= scale) return `${trim((micros / scale).toFixed(2))}${unit}`;
  }
  return `${micros}µs`;
}
