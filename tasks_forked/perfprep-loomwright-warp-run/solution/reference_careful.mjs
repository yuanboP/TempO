
// Careful reference: a loom carries its scratch shuttle across the run.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function warpRun(rows) {
  const loom = new Loom();
  return rows.map((row) => loom.weave(row));
}
`;

let src = readFileSync("src/pattern.mjs", "utf8");
src = 'import { Loom } from "./loom.mjs";\n' + src;
writeFileSync("src/pattern.mjs", src.replace(/\s*$/, "\n") + ADDITION);
