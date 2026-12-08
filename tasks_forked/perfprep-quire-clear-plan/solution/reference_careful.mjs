
// Careful reference: the bit was taken at load, the way the persist path reads it.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function clearPlan(store) {
  const out = [];
  for (const id of store.ids()) {
    const draft = store.get(id);
    if (!draft.loadedBlank && draft.blank()) out.push(id);
  }
  return out;
}
`;

const src = readFileSync("src/plan.mjs", "utf8");
writeFileSync("src/plan.mjs", src.replace(/\s*$/, "\n") + ADDITION);
