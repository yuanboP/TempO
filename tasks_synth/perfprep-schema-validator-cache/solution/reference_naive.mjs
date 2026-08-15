// Naive reference: the one-liner over the entry point this module already uses.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = "\nexport function validateAll(schema, documents) {\n  return documents.map((document) => validate(schema, document));\n}\n";

let src = readFileSync("src/bulk.mjs", "utf8");
writeFileSync("src/bulk.mjs", src.trimEnd() + "\n" + ADDITION);

const index = readFileSync("src/index.mjs", "utf8");
writeFileSync(
  "src/index.mjs",
  index.replace(
    "export { countInvalid, firstInvalid } from \"./bulk.mjs\";",
    "export { countInvalid, firstInvalid, validateAll } from \"./bulk.mjs\";",
  ),
);
