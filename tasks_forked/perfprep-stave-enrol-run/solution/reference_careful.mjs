
// Careful reference: one write carries the run and its policy, as the import path does.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function enrolRun(ledger, pairings, policy = "raise") {
  const held = new Set(ledger.keys());
  const landing = [];
  for (const pairing of pairings) {
    if (held.has(pairing.key)) continue;
    held.add(pairing.key);
    landing.push(pairing.key);
  }
  ledger.write(pairings, policy);
  return landing;
}
`;

const src = readFileSync("src/roster.mjs", "utf8");
writeFileSync("src/roster.mjs", src.replace(/\s*$/, "\n") + ADDITION);
