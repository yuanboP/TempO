
export class Clash extends Error {
  constructor(key) {
    super(`the ledger already carries ${key}`);
    this.key = key;
  }
}

export class BadPolicy extends Error {}

const POLICIES = ["raise", "nothing"];

export class Ledger {
  constructor() {
    this.rows = new Map();
    this.writes = 0;
  }

  write(pairings, policy = "raise") {
    if (!POLICIES.includes(policy)) throw new BadPolicy(String(policy));
    this.writes += 1;
    // Settle the whole run before anything lands, so a clash leaves nothing behind.
    const landing = new Map();
    for (const pairing of pairings) {
      const clash = this.rows.has(pairing.key) || landing.has(pairing.key);
      if (clash) {
        if (policy === "raise") throw new Clash(pairing.key);
        continue;
      }
      landing.set(pairing.key, pairing);
    }
    for (const [key, pairing] of landing) this.rows.set(key, pairing);
    return landing.size;
  }

  post(pairing, policy = "raise") {
    return this.write([pairing], policy);
  }

  carries(key) {
    return this.rows.has(key);
  }

  keys() {
    return [...this.rows.keys()];
  }

  get size() {
    return this.rows.size;
  }
}
