// Naive reference: one counter, one increment, like every other helper here.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = "\nexport function recordCounts(client, counts) {\n  const entries = Object.entries(counts);\n  for (const [name, value] of entries) client.increment(name, value);\n  return entries.length;\n}\n";

const src = readFileSync("src/instrument.mjs", "utf8");
writeFileSync("src/instrument.mjs", src.trimEnd() + "\n" + ADDITION);

const index = readFileSync("src/index.mjs", "utf8");
writeFileSync(
  "src/index.mjs",
  index.replace(
    "export { fail, hit, hitAll } from \"./instrument.mjs\";",
    "export { fail, hit, hitAll, recordCounts } from \"./instrument.mjs\";",
  ),
);
