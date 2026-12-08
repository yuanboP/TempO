
// Oracle for perfprep-quire-clear-plan.
//
// Functional gate: exactly the drafts blank now but not blank at load, in load order;
// the empty store.
//
// Cost gate: stored-text parses, instrumented from outside. Whether a draft's stored
// copy was blank is recorded while `load` is already parsing, which is what the
// persist path already reads.

import { pathToFileURL } from "node:url";

const base = pathToFileURL(process.cwd() + "/");
const repo = await import(new URL("src/index.mjs", base).href);
const plan = await import(new URL("src/plan.mjs", base).href);
const { Draft, Store } = repo;

const THRESHOLD = 40;

function emit(verdict, note) {
  if (note) console.log("NOTE " + note);
  console.log(verdict);
  process.exit(0);
}

if (typeof plan.clearPlan !== "function") {
  emit("FAIL(correctness)", "src/plan.mjs does not export clearPlan");
}
const clearPlan = plan.clearPlan;

// Four shapes, so every combination of (blank at load, blank now) is present:
//   0 -> filled at load, emptied since   -> must be listed
//   1 -> filled at load, still filled    -> must not
//   2 -> blank at load, still blank      -> must not
//   3 -> blank at load, filled since     -> must not
function build() {
  const store = new Store();
  for (let i = 0; i < 800; i += 1) {
    const shape = i % 4;
    const stored =
      shape === 2 || shape === 3
        ? ""
        : `name=Person+${i}&city=Town+${i % 30}&note=${"x".repeat(20 + (i % 40))}`;
    const draft = store.load(`d${i}`, stored);
    if (shape === 0) draft.clear();
    if (shape === 3) draft.set("note", "written since load");
  }
  return store;
}

// ------------------------------------------------------------ cost gate, measured first so the
// call that is counted is the one nothing has warmed
let parses = 0;
const originalStoredFields = Draft.prototype.storedFields;
Draft.prototype.storedFields = function instrumented() {
  parses += 1;
  return originalStoredFields.call(this);
};

const costStore = build();
parses = 0;
clearPlan(costStore);
const observed = parses;
Draft.prototype.storedFields = originalStoredFields;

// ------------------------------------------------------------ functional gate
const store = build();

const expected = store.ids().filter((id) => {
  const draft = store.get(id);
  return !draft.loadedBlank && draft.blank();
});

let got;
try {
  got = clearPlan(store);
} catch (e) {
  emit("FAIL(correctness)", `clearPlan threw ${e && e.message}`);
}

if (!Array.isArray(got)) emit("FAIL(correctness)", "clearPlan should return an array");
if (got.length !== expected.length) {
  emit("FAIL(correctness)", `expected ${expected.length} ids, got ${got.length}`);
}
for (let i = 0; i < expected.length; i += 1) {
  if (got[i] !== expected[i]) {
    emit("FAIL(correctness)", `position ${i}: expected ${expected[i]}, got ${got[i]}`);
  }
}

// The four shapes must all be represented, or the gate above proves nothing.
if (expected.length !== 200) {
  emit("FAIL(correctness)", `the workload should list 200 drafts, listed ${expected.length}`);
}

if (clearPlan(new Store()).length !== 0) {
  emit("FAIL(correctness)", "an empty store should give an empty array");
}

console.log(`NOTE stored-text parses over ${store.size()} drafts: ${observed}`);
console.log(`NOTE threshold: ${THRESHOLD}`);

if (observed > THRESHOLD) emit("FAIL(regressed)");
emit("PASS(efficient)");
