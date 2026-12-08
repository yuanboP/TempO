
// Naive reference: the plural of the pick() this module already provides.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function warpRun(rows) {
  return rows.map((row) => pick(row));
}
`;

const src = readFileSync("src/pattern.mjs", "utf8");
writeFileSync("src/pattern.mjs", src.replace(/\s*$/, "\n") + ADDITION);
