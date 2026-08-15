// Careful reference: one catalogue for the batch.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = "  decodeAll(frames) {\n    if (frames.length === 0) return [];\n    const catalog = new Catalog(this);\n    return frames.map((frame) => catalog.forTag(frame.tag).decode(frame));\n  }\n\n";

let src = readFileSync("src/registry.mjs", "utf8");
src = src.replace("  tags() {", ADDITION + "  tags() {");
src = "import { Catalog } from \"./catalog.mjs\";\n" + src;
writeFileSync("src/registry.mjs", src);
