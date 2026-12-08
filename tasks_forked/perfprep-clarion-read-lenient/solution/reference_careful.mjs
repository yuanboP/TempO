
// Careful reference: the codec was compiled with its label map, as the strict path uses.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function readLenient(codec, objects) {
  return objects.map((object) => {
    const named = Object.keys(object).filter((key) => object[key] !== null);
    if (named.length === 0) throw new NoAlternative("(no non-null field)");
    if (named.length > 1) throw new Ambiguous(named.join(","));
    const label = named[0];
    const alternative = codec.forLabel(label);
    return { name: alternative.name, value: alternative.read(object[label]), label };
  });
}
`;

let src = readFileSync("src/lenient.mjs", "utf8");
src = src.replace('import { NoAlternative } from "./alternative.mjs";',
  'import { Ambiguous, NoAlternative } from "./alternative.mjs";');
writeFileSync("src/lenient.mjs", src.replace(/\s*$/, "\n") + ADDITION);
