
// Careful reference: ask whether the frames already share an index, as align does.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function stack(frames) {
  if (frames.length === 0) return [];
  const keys = [];
  const seen = new Set();
  for (const frame of frames) {
    for (const key of frame.index.keys) {
      if (!seen.has(key)) {
        seen.add(key);
        keys.push(key);
      }
    }
  }
  const target = new Index(keys);
  const laid = frames.map((frame) => (frame.index.sameAs(target) ? frame : frame.reindex(target)));
  return target.keys.map((key, i) => [key, ...laid.map((frame) => frame.readings[i])]);
}
`;

let src = readFileSync("src/combine.mjs", "utf8");
src = 'import { Index } from "./index-key.mjs";\n' + src;
writeFileSync("src/combine.mjs", src.replace(/\s*$/, "\n") + ADDITION);
