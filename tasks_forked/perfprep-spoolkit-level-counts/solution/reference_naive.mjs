
// Naive reference: over the records() this module already provides.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function levelCounts(spool) {
  const out = {};
  for (const record of records(spool)) {
    out[record.level] = (out[record.level] || 0) + 1;
  }
  return out;
}
`;

const src = readFileSync("src/report.mjs", "utf8");
writeFileSync("src/report.mjs", src.replace(/\s*$/, "\n") + ADDITION);
