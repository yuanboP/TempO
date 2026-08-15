// Careful reference: queue every write, paint once.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = "\nexport function applyStyles(renderer, updates) {\n  let written = 0;\n  for (const [id, styles] of Object.entries(updates)) {\n    for (const [property, value] of Object.entries(styles)) {\n      renderer.queue({ id, kind: \"style\", property, value });\n      written += 1;\n    }\n  }\n  renderer.flush();\n  return written;\n}\n";

const src = readFileSync("src/theme.mjs", "utf8");
writeFileSync("src/theme.mjs", src.trimEnd() + "\n" + ADDITION);

const index = readFileSync("src/index.mjs", "utf8");
writeFileSync(
  "src/index.mjs",
  index.replace(
    "export { highlight, paint, reset } from \"./theme.mjs\";",
    "export { highlight, paint, reset, applyStyles } from \"./theme.mjs\";",
  ),
);
