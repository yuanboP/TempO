// Naive reference: ask every watcher about every path. Correct, and the shortest
// thing that answers the question in the shape it was asked.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = "  matchedPaths(paths) {\n    const out = {};\n    for (const watcher of this.watchers) {\n      out[watcher.name] = paths.filter((path) => watcher.matches(path));\n    }\n    return out;\n  }\n\n";

let src = readFileSync("src/registry.mjs", "utf8");
src = src.replace("  names() {", ADDITION + "  names() {");
writeFileSync("src/registry.mjs", src);
