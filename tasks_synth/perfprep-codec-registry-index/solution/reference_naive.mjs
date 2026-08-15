// Naive reference: resolve each frame the way forTag does.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = "  decodeAll(frames) {\n    return frames.map((frame) => this.forTag(frame.tag).decode(frame));\n  }\n\n";

let src = readFileSync("src/registry.mjs", "utf8");
src = src.replace("  tags() {", ADDITION + "  tags() {");
writeFileSync("src/registry.mjs", src);
