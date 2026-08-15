// Naive reference: resolve straight from the filesystem, the way resolveFrom is
// meant to be called.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = "\nexport function reachable(fs, entry) {\n  const seen = new Set([entry]);\n  const stack = [entry];\n  while (stack.length > 0) {\n    const current = stack.pop();\n    for (const specifier of importsOf(fs, current)) {\n      const resolved = resolveFrom(fs, dirOf(current), specifier);\n      if (seen.has(resolved)) continue;\n      seen.add(resolved);\n      stack.push(resolved);\n    }\n  }\n  return [...seen].sort();\n}\n";

let src = readFileSync("src/graph.mjs", "utf8");
src = "import { dirOf, resolveFrom } from \"./resolve.mjs\";\n" + src;
writeFileSync("src/graph.mjs", src.trimEnd() + "\n" + ADDITION);

const index = readFileSync("src/index.mjs", "utf8");
writeFileSync(
  "src/index.mjs",
  index.replace(
    "export { entryPoints, importCount, isLeaf } from \"./graph.mjs\";",
    "export { entryPoints, importCount, isLeaf, reachable } from \"./graph.mjs\";",
  ),
);
