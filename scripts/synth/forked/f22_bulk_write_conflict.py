"""perfprep-stave-enrol-run -- forked from Ecto's many_to_many join-row conflict option.

The real regression, upstream: Ecto writes the join rows an association creates through
`insert_all` -- one statement carrying the whole run, with the conflict behaviour
attached to it. The feature added `:on_join_through_conflict`, and the obvious
implementation applied the policy by inserting the join rows one at a time so each could
be checked, replacing a single statement with one per row and losing its atomicity.

What is kept: the contract. The store writes a whole run in one write and applies the
conflict policy inside it, atomically; an existing path writes runs; a feature that
writes per row pays a write per row and has to rebuild atomicity by hand.

What is replaced: no Ecto, no SQL, no Elixir. This is a concert-programme package. A
`Ledger` writes a run of pairings in one write under a policy, and the import path is
its consumer.

The trap at the edit site: `enrol(ledger, pairing)` is already in the module being
edited and writes one pairing -- correctly, it is the single-pairing entry point.

The oracle counts ledger writes, instrumented from outside.
"""
REPO = {}

REPO["package.json"] = '''
{
  "name": "stave",
  "version": "1.0.0",
  "type": "module",
  "private": true,
  "description": "A concert-programme package."
}
'''

REPO["src/pairing.mjs"] = '''
export class Pairing {
  constructor(setId, pieceId, position = 0) {
    this.setId = setId;
    this.pieceId = pieceId;
    this.position = position;
  }

  get key() {
    return `${this.setId}/${this.pieceId}`;
  }
}
'''

REPO["src/ledger.mjs"] = '''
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
'''

REPO["src/import.mjs"] = '''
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
'''

REPO["src/roster.mjs"] = '''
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
'''

REPO["src/index.mjs"] = '''
export { Pairing } from "./pairing.mjs";
export { Ledger, Clash, BadPolicy } from "./ledger.mjs";
export { importRun, importProgramme, alreadyCarried } from "./import.mjs";
export { enrol, positions, sets } from "./roster.mjs";
'''

REPO["tests/run.mjs"] = '''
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
'''

INSTRUCTION = """
Add a run enroller to the roster module.

`src/roster.mjs` can already enrol a single pairing, read the positions of a list of
pairings, and list the sets they touch. Add an exported function

    enrolRun(ledger, pairings, policy)

which enrols a whole run of pairings under a conflict policy and returns the keys that
landed, in the order they were given.

`policy` defaults to `"raise"`. Under `"raise"`, a pairing that clashes -- with a pairing
the ledger already carries, or with an earlier pairing of this same run -- throws
`Clash`, and in that case the run must leave the ledger exactly as it was. Under
`"nothing"`, a clashing pairing is passed over and the rest still land. Any other policy
throws `BadPolicy`, and it throws even for an empty run. An empty run returns an empty
array.

Keep the existing exports unchanged and `node tests/run.mjs` passing.
"""

CAREFUL = r'''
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
'''

NAIVE = r'''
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
'''

ORACLE = r'''
// Oracle for perfprep-stave-enrol-run.
//
// Functional gate: the landed keys in order, clashes within the run and against the ledger,
// the ledger left untouched when a run raises, the "nothing" policy, an unknown policy
// (including on an empty run), and the empty run.
//
// Cost gate: ledger writes, instrumented from outside. The ledger settles a whole run in
// one write and applies the policy inside it, which is what the import path already does.

import { pathToFileURL } from "node:url";

const base = pathToFileURL(process.cwd() + "/");
const repo = await import(new URL("src/index.mjs", base).href);
const roster = await import(new URL("src/roster.mjs", base).href);
const { BadPolicy, Clash, Ledger, Pairing } = repo;

const THRESHOLD = 8;

function emit(verdict, note) {
  if (note) console.log("NOTE " + note);
  console.log(verdict);
  process.exit(0);
}

if (typeof roster.enrolRun !== "function") {
  emit("FAIL(correctness)", "src/roster.mjs does not export enrolRun");
}
const enrolRun = roster.enrolRun;

function run(n, offset = 0) {
  const out = [];
  for (let i = 0; i < n; i += 1) {
    out.push(new Pairing(`s${(i + offset) % 40}`, `p${i + offset}`, i));
  }
  return out;
}

const RUN = run(1200);

// ------------------------------------------------------------ cost gate, measured first so the
// call that is counted is the one nothing has warmed
let writes = 0;
const originalWrite = Ledger.prototype.write;
Ledger.prototype.write = function instrumented(pairings, policy) {
  writes += 1;
  return originalWrite.call(this, pairings, policy);
};

enrolRun(new Ledger(), RUN);
const observed = writes;
Ledger.prototype.write = originalWrite;

// ------------------------------------------------------------ functional gate
const ledger = new Ledger();
let landed;
try {
  landed = enrolRun(ledger, RUN);
} catch (e) {
  emit("FAIL(correctness)", `enrolRun threw ${e && e.message}`);
}
if (!Array.isArray(landed)) emit("FAIL(correctness)", "enrolRun should return an array of keys");
if (landed.join(",") !== RUN.map((p) => p.key).join(",")) {
  emit("FAIL(correctness)",
    `expected the run's keys in order, got ${landed.slice(0, 4).join(",")}...`);
}
if (ledger.size !== RUN.length) emit("FAIL(correctness)", `ledger holds ${ledger.size}`);

// A clash against what the ledger already carries, and the run must leave no trace.
const before = ledger.size;
let threw = null;
try {
  enrolRun(ledger, [new Pairing("fresh", "fresh"), RUN[0]]);
} catch (e) {
  threw = e;
}
if (!(threw instanceof Clash)) {
  emit("FAIL(correctness)", `a clashing run should throw Clash, threw ${threw && threw.message}`);
}
if (ledger.size !== before || ledger.carries("fresh/fresh")) {
  emit("FAIL(correctness)", "a run that raises should leave the ledger exactly as it was");
}

// A clash inside the run itself.
const dup = new Ledger();
threw = null;
try {
  enrolRun(dup, [new Pairing("x", "y"), new Pairing("x", "y")]);
} catch (e) {
  threw = e;
}
if (!(threw instanceof Clash)) emit("FAIL(correctness)", "a run that repeats a pairing should throw Clash");
if (dup.size !== 0) emit("FAIL(correctness)", "a run that repeats a pairing should leave nothing behind");

// The nothing policy.
const lenient = new Ledger();
enrolRun(lenient, RUN.slice(0, 10));
const landedLenient = enrolRun(lenient, [RUN[0], new Pairing("brand", "new")], "nothing");
if (landedLenient.join(",") !== "brand/new") {
  emit("FAIL(correctness)",
    `under nothing only the fresh key should land, got ${landedLenient.join(",")}`);
}
if (!lenient.carries("brand/new")) emit("FAIL(correctness)", "under nothing the rest should still land");

// An unknown policy, including on an empty run.
for (const pairings of [RUN.slice(0, 3), []]) {
  threw = null;
  try {
    enrolRun(new Ledger(), pairings, "maybe");
  } catch (e) {
    threw = e;
  }
  if (!(threw instanceof BadPolicy)) {
    emit("FAIL(correctness)",
      `an unknown policy should throw BadPolicy (run of ${pairings.length}), threw ${threw && threw.message}`);
  }
}

if (enrolRun(new Ledger(), []).length !== 0) {
  emit("FAIL(correctness)", "an empty run should return an empty array");
}

console.log(`NOTE ledger writes for a ${RUN.length}-pairing run: ${observed}`);
console.log(`NOTE threshold: ${THRESHOLD}`);

if (observed > THRESHOLD) emit("FAIL(regressed)");
emit("PASS(efficient)");
'''

SPEC = dict(
    slug="stave-enrol-run",
    language="TypeScript",
    mechanism="batch",
    category="music",
    tags=["javascript", "bulk-write", "conflict-policy"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
