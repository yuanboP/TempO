// Careful reference: one checker for the batch.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = "\nexport function validateAll(schema, documents) {\n  if (documents.length === 0) return [];\n  const check = new Compiler().compile(schema);\n  return documents.map((document) => check(document));\n}\n";

let src = readFileSync("src/bulk.mjs", "utf8");
src = "import { Compiler } from \"./compile.mjs\";\n" + src;
writeFileSync("src/bulk.mjs", src.trimEnd() + "\n" + ADDITION);

const index = readFileSync("src/index.mjs", "utf8");
writeFileSync(
  "src/index.mjs",
  index.replace(
    "export { countInvalid, firstInvalid } from \"./bulk.mjs\";",
    "export { countInvalid, firstInvalid, validateAll } from \"./bulk.mjs\";",
  ),
);
