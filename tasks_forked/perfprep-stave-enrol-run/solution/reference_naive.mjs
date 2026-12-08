
// Naive reference: the plural of the enrol() this module already provides.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function enrolRun(ledger, pairings, policy = "raise") {
  if (policy !== "raise" && policy !== "nothing") ledger.write([], policy);
  const seen = new Set();
  if (policy === "raise") {
    for (const pairing of pairings) {
      if (ledger.carries(pairing.key) || seen.has(pairing.key)) throw new Clash(pairing.key);
      seen.add(pairing.key);
    }
    seen.clear();
  }
  const landed = [];
  for (const pairing of pairings) {
    if (seen.has(pairing.key)) continue;
    seen.add(pairing.key);
    if (enrol(ledger, pairing, policy) === 1) landed.push(pairing.key);
  }
  return landed;
}
`;

let src = readFileSync("src/roster.mjs", "utf8");
src = 'import { Clash } from "./ledger.mjs";\n' + src;
writeFileSync("src/roster.mjs", src.replace(/\s*$/, "\n") + ADDITION);
