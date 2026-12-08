
// Careful reference: the spool streams, the way the summary path reads it.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function levelCounts(spool) {
  const out = {};
  spool.stream((record) => {
    out[record.level] = (out[record.level] || 0) + 1;
  });
  return out;
}
`;

const src = readFileSync("src/report.mjs", "utf8");
writeFileSync("src/report.mjs", src.replace(/\s*$/, "\n") + ADDITION);
