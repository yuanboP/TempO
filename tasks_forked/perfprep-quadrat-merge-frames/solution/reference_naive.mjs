
// Naive reference: over the pairUp() this module already provides.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function stack(frames) {
  if (frames.length === 0) return [];
  let rows = frames[0].index.keys.map((key, i) => [key, frames[0].readings[i]]);
  for (let f = 1; f < frames.length; f += 1) {
    const paired = pairUp(frames[0], frames[f]);
    const seen = new Map(rows.map((row) => [row[0], row]));
    for (const [key, , right] of paired) {
      const row = seen.get(key);
      if (row) row.push(right);
      else {
        const fresh = [key, ...new Array(f).fill(null), right];
        rows.push(fresh);
        seen.set(key, fresh);
      }
    }
    for (const row of rows) if (row.length === f + 1) row.push(null);
  }
  return rows;
}
`;

const src = readFileSync("src/combine.mjs", "utf8");
writeFileSync("src/combine.mjs", src.replace(/\s*$/, "\n") + ADDITION);
