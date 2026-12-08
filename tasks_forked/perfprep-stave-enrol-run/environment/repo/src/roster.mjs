
export function enrol(ledger, pairing, policy = "raise") {
  return ledger.post(pairing, policy);
}

export function positions(pairings) {
  const out = new Map();
  for (const pairing of pairings) out.set(pairing.key, pairing.position);
  return out;
}

export function sets(pairings) {
  const seen = [];
  for (const pairing of pairings) if (!seen.includes(pairing.setId)) seen.push(pairing.setId);
  return seen;
}
