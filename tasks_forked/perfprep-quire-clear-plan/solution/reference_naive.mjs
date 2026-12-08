
// Naive reference: over the wasBlank() this module already provides.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function clearPlan(store) {
  return store.ids().filter((id) => {
    const draft = store.get(id);
    return !wasBlank(draft) && draft.blank();
  });
}
`;

const src = readFileSync("src/plan.mjs", "utf8");
writeFileSync("src/plan.mjs", src.replace(/\s*$/, "\n") + ADDITION);
