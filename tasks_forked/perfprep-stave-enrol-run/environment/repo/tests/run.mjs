
import { BadPolicy, Clash, Ledger, Pairing } from "../src/index.mjs";
import { alreadyCarried, importProgramme, importRun } from "../src/import.mjs";
import { enrol, positions, sets } from "../src/roster.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

function pairings() {
  return [new Pairing("s1", "p1", 0), new Pairing("s1", "p2", 1), new Pairing("s2", "p1", 0)];
}

const ledger = new Ledger();
assert(ledger.write(pairings()) === 3, "write returns how many landed");
assert(ledger.size === 3, "size");
assert(ledger.carries("s1/p2"), "carries");

let threw = false;
try {
  ledger.write([new Pairing("s1", "p1")]);
} catch (e) {
  threw = e instanceof Clash;
}
assert(threw, "a clash raises under the default policy");

assert(ledger.write([new Pairing("s1", "p1"), new Pairing("s3", "p9")], "nothing") === 1,
  "under nothing, the clash is passed over and the rest lands");
assert(ledger.carries("s3/p9"), "the non-clashing row landed");

const atomic = new Ledger();
atomic.write([new Pairing("s1", "p1")]);
try {
  atomic.write([new Pairing("s9", "p9"), new Pairing("s1", "p1")]);
} catch (e) {
  /* expected */
}
assert(!atomic.carries("s9/p9"), "a run that raises leaves nothing behind");

let badPolicy = false;
try {
  new Ledger().write([], "maybe");
} catch (e) {
  badPolicy = e instanceof BadPolicy;
}
assert(badPolicy, "an unknown policy raises BadPolicy");

const fresh = new Ledger();
assert(importRun(fresh, pairings()) === 3, "importRun");
assert(importProgramme(new Ledger(), [pairings(), [new Pairing("s4", "p1")]]) === 4,
  "importProgramme");
assert(alreadyCarried(fresh, [new Pairing("s1", "p1")]).join(",") === "s1/p1", "alreadyCarried");

const one = new Ledger();
assert(one.post(new Pairing("s0", "p0")) === 1, "post");
assert(enrol(one, new Pairing("s1", "p1")) === 1, "enrol");
assert(positions(pairings()).get("s1/p2") === 1, "positions");
assert(sets(pairings()).join(",") === "s1,s2", "sets");

console.log("ok");
