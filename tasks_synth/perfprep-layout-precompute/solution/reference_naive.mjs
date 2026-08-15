// Naive reference: walk the columns, asking each how wide it is.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = "\nexport function cellAt(grid, x, y) {\n  if (x < 0 || y < 0) return null;\n  if (grid.columnCount() === 0 || grid.rows === 0) return null;\n  const row = rowAt(grid, y);\n  if (row === null) return null;\n  let edge = 0;\n  for (let i = 0; i < grid.columns.length; i += 1) {\n    edge += grid.columns[i].width();\n    if (x < edge) return { column: i, row };\n  }\n  return null;\n}\n";
const EXTRA = "";

let src = readFileSync("src/pointer.mjs", "utf8");
if (EXTRA) src = EXTRA + src;
writeFileSync("src/pointer.mjs", src.trimEnd() + "\n" + ADDITION);

const index = readFileSync("src/index.mjs", "utf8");
writeFileSync(
  "src/index.mjs",
  index.replace(
    "export { insideGrid, rowAt } from \"./pointer.mjs\";",
    "export { insideGrid, rowAt, cellAt } from \"./pointer.mjs\";",
  ),
);
