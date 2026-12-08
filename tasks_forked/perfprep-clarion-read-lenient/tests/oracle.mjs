
// Oracle for perfprep-clarion-read-lenient.
//
// Functional gate: one result per object in order agreeing with the strict reader, nulls
// ignored, no-field and multi-field objects rejected, an undeclared label going through
// the unknown alternative, and the empty batch.
//
// Cost gate: alternative visits, instrumented from outside. A codec is compiled with its
// label map, which is what the strict read path already uses.

import { pathToFileURL } from "node:url";

const base = pathToFileURL(process.cwd() + "/");
const repo = await import(new URL("src/index.mjs", base).href);
const lenient = await import(new URL("src/lenient.mjs", base).href);
const { Alternative, Ambiguous, Codec, NoAlternative } = repo;
const { read } = repo;

const THRESHOLD = 4000;

function emit(verdict, note) {
  if (note) console.log("NOTE " + note);
  console.log(verdict);
  process.exit(0);
}

if (typeof lenient.readLenient !== "function") {
  emit("FAIL(correctness)", "src/lenient.mjs does not export readLenient");
}
const readLenient = lenient.readLenient;

const LABELS = [];
for (let i = 0; i < 160; i += 1) LABELS.push(`sig${i}`);

function build(withUnknown = true) {
  const alternatives = LABELS.map((label, i) =>
    new Alternative(label, `signal-${i}`, (v) => `${label}:${v}`));
  const unknown = withUnknown ? new Alternative("?", "unknown", (v) => v) : null;
  return new Codec(alternatives, unknown);
}

const OBJECTS = [];
for (let i = 0; i < 900; i += 1) {
  const label = i % 17 === 0 ? `never${i % 6}` : LABELS[i % LABELS.length];
  OBJECTS.push({ [label]: `v${i}`, spare: null, other: null });
}

// ------------------------------------------------------------ cost gate, measured first so the
// call that is counted is the one nothing has warmed
let visits = 0;
const originalOrder = Codec.prototype.order;
Codec.prototype.order = function instrumented() {
  const all = originalOrder.call(this);
  visits += all.length;
  return all;
};

readLenient(build(), OBJECTS);
const observed = visits;
Codec.prototype.order = originalOrder;

// ------------------------------------------------------------ functional gate
const codec = build();

let got;
try {
  got = readLenient(codec, OBJECTS);
} catch (e) {
  emit("FAIL(correctness)", `readLenient threw ${e && e.message}`);
}

if (!Array.isArray(got)) emit("FAIL(correctness)", "readLenient should return an array");
if (got.length !== OBJECTS.length) {
  emit("FAIL(correctness)", `expected ${OBJECTS.length} results, got ${got.length}`);
}
for (let i = 0; i < OBJECTS.length; i += 1) {
  const want = read(codec, OBJECTS[i]);
  const have = got[i];
  if (!have || have.name !== want.name || have.value !== want.value || have.label !== want.label) {
    emit("FAIL(correctness)",
      `object ${i}: expected ${JSON.stringify(want)}, got ${JSON.stringify(have)}`);
  }
}

if (!OBJECTS.some((o) => Object.keys(o).some((k) => k.startsWith("never")))) {
  emit("FAIL(correctness)", "the workload should include undeclared labels");
}
if (!got.some((r) => r.name === "unknown")) {
  emit("FAIL(correctness)", "an undeclared label should go through the unknown alternative");
}

for (const [bad, want] of [[{ a: null }, NoAlternative], [{ sig0: 1, sig1: 2 }, Ambiguous]]) {
  let threw = null;
  try {
    readLenient(codec, [bad]);
  } catch (e) {
    threw = e;
  }
  if (!(threw instanceof want)) {
    emit("FAIL(correctness)",
      `${JSON.stringify(bad)} should throw ${want.name}, threw ${threw && threw.constructor.name}`);
  }
}

let threw = null;
try {
  readLenient(build(false), [{ nevermind: 1 }]);
} catch (e) {
  threw = e;
}
if (!(threw instanceof NoAlternative)) {
  emit("FAIL(correctness)", "a closed codec should throw NoAlternative for an undeclared label");
}

if (readLenient(codec, []).length !== 0) {
  emit("FAIL(correctness)", "an empty batch should give an empty array");
}

console.log(`NOTE alternative visits for ${OBJECTS.length} objects over ${codec.size} alternatives: ${observed}`);
console.log(`NOTE threshold: ${THRESHOLD}`);

if (observed > THRESHOLD) emit("FAIL(regressed)");
emit("PASS(efficient)");
