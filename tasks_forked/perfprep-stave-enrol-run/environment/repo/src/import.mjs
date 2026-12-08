
export function importRun(ledger, pairings, policy = "raise") {
  return ledger.write(pairings, policy);
}

export function importProgramme(ledger, programme, policy = "raise") {
  let landed = 0;
  for (const set of programme) landed += ledger.write(set, policy);
  return landed;
}

export function alreadyCarried(ledger, pairings) {
  return pairings.filter((p) => ledger.carries(p.key)).map((p) => p.key);
}
