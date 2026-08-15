// Naive reference: check each upstream, the way check() does.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = "\nexport function checkAll(client, upstreams) {\n  return upstreams.map(({ host, path }) => ({\n    host,\n    path,\n    healthy: check(client, host, path),\n  }));\n}\n";

const src = readFileSync("src/health.mjs", "utf8");
writeFileSync("src/health.mjs", src.trimEnd() + "\n" + ADDITION);

const index = readFileSync("src/index.mjs", "utf8");
writeFileSync(
  "src/index.mjs",
  index.replace(
    "export { check, checkTwice, summarise } from \"./health.mjs\";",
    "export { check, checkTwice, summarise, checkAll } from \"./health.mjs\";",
  ),
);
