// Careful reference: the grouping the CLI lists is also a shortlist.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = "  matchedPaths(paths) {\n    const out = {};\n    for (const watcher of this.watchers) out[watcher.name] = [];\n    const wildcard = this.byExtension.get(ANY) || [];\n    for (const path of paths) {\n      const own = this.byExtension.get(extensionOfPath(path)) || [];\n      const candidates = own === wildcard ? own : own.concat(wildcard);\n      for (const watcher of candidates) {\n        if (watcher.matches(path)) out[watcher.name].push(path);\n      }\n    }\n    return out;\n  }\n\n";

let src = readFileSync("src/registry.mjs", "utf8");
src = src.replace("  names() {", ADDITION + "  names() {");
src = "import { ANY, extensionOfPath } from \"./matcher.mjs\";\n" + src;
writeFileSync("src/registry.mjs", src);
