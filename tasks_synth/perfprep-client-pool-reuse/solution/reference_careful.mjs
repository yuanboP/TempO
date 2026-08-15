// Careful reference: one session per host, in input order.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = "\nexport function checkAll(client, upstreams) {\n  const sessions = new Map();\n  try {\n    return upstreams.map(({ host, path }) => {\n      let session = sessions.get(host);\n      if (session === undefined) {\n        session = client.session(host);\n        sessions.set(host, session);\n      }\n      return { host, path, healthy: session.request(path).status === 200 };\n    });\n  } finally {\n    for (const session of sessions.values()) session.close();\n  }\n}\n";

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
