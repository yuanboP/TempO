
// Naive reference: over the fieldsOf() this module already provides.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function encodeRows(registry, name, rows) {
  const shape = registry.shape(name);
  return rows.map((row) => applyPlan(fieldsOf(shape), row));
}
`;

let src = readFileSync("src/forms.mjs", "utf8");
src = 'import { applyPlan } from "./writer.mjs";\n' + src;
writeFileSync("src/forms.mjs", src.replace(/\s*$/, "\n") + ADDITION);
