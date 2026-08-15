// Naive reference: compose the helpers that already exist.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = "\nexport function overview(root) {\n  return {\n    imports: importsOf(root),\n    identifiers: identifiers(root),\n    declares: countKind(root, \"declare\"),\n    blocks: countKind(root, \"block\"),\n    depth: depth(root),\n    lines: lines(root),\n  };\n}\n";

const src = readFileSync("src/report.mjs", "utf8");
writeFileSync("src/report.mjs", src.trimEnd() + "\n" + ADDITION);

const index = readFileSync("src/index.mjs", "utf8");
writeFileSync(
  "src/index.mjs",
  index.replace(
    "export { countKind, depth, identifiers, importsOf, lines } from \"./report.mjs\";",
    "export { countKind, depth, identifiers, importsOf, lines, overview } from \"./report.mjs\";",
  ),
);
