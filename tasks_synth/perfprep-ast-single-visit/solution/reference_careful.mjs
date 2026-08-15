// Careful reference: gather everything on the walk that has to happen anyway.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = "\nexport function overview(root) {\n  const imports = [];\n  const names = [];\n  let declares = 0;\n  let blocks = 0;\n  let last = 0;\n  walk(root, (node) => {\n    if (node.type === \"import\") imports.push(node.name);\n    else if (node.type === \"ident\" && node.name !== undefined) names.push(node.name);\n    else if (node.type === \"declare\") declares += 1;\n    if (node.type === \"block\") blocks += 1;\n    if (typeof node.line === \"number\" && node.line > last) last = node.line;\n  });\n  return {\n    imports,\n    identifiers: names,\n    declares,\n    blocks,\n    depth: depth(root),\n    lines: last,\n  };\n}\n";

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
