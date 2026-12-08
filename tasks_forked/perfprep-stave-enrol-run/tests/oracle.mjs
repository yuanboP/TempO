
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
