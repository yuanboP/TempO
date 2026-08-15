// Naive reference: walk with the directDeps that already exists.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = "\nexport function reachable(fs, entry) {\n  const seen = new Set([entry]);\n  const stack = [entry];\n  while (stack.length > 0) {\n    const current = stack.pop();\n    for (const resolved of directDeps(fs, current)) {\n      if (seen.has(resolved)) continue;\n      seen.add(resolved);\n      stack.push(resolved);\n    }\n  }\n  return [...seen].sort();\n}\n";

let src = readFileSync("src/graph.mjs", "utf8");
writeFileSync("src/graph.mjs", src.trimEnd() + "\n" + ADDITION);

const index = readFileSync("src/index.mjs", "utf8");
writeFileSync(
  "src/index.mjs",
  index.replace(
    "export { directDeps, entryPoints, importCount, isLeaf } from \"./graph.mjs\";",
    "export { directDeps, entryPoints, importCount, isLeaf, reachable } from \"./graph.mjs\";",
  ),
);
