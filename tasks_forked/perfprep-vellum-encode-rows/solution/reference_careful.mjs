
// Careful reference: the plan was built when the shape was registered.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function encodeRows(registry, name, rows) {
  const plan = registry.planFor(name);
  return rows.map((row) => applyPlan(plan, row));
}
`;

let src = readFileSync("src/forms.mjs", "utf8");
src = 'import { applyPlan } from "./writer.mjs";\n' + src;
writeFileSync("src/forms.mjs", src.replace(/\s*$/, "\n") + ADDITION);
