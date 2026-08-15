// Careful reference: the exporter's tab stops are the column edges.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = "\nexport function cellAt(grid, x, y) {\n  if (!insideGrid(grid, x, y)) return null;\n  if (grid.columnCount() === 0 || grid.rows === 0) return null;\n  const row = rowAt(grid, y);\n  if (row === null) return null;\n  const stops = tabStops(grid);\n  let column = 0;\n  while (stops[column + 1] <= x) column += 1;\n  return { column, row };\n}\n";
const EXTRA = "import { tabStops } from \"./exporter.mjs\";\n";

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
