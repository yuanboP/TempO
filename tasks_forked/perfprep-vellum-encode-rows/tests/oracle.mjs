
// Oracle for perfprep-vellum-encode-rows.
//
// Functional gate: one encoding per row in order, agreeing with the package's own
// single-row writer; the empty row list; an unregistered name, including with no rows.
//
// Cost gate: shape walks, instrumented from outside. A shape is walked when it is
// registered and the plan is kept, which is what the writer already uses.

import { pathToFileURL } from "node:url";

const base = pathToFileURL(process.cwd() + "/");
const repo = await import(new URL("src/index.mjs", base).href);
const forms = await import(new URL("src/forms.mjs", base).href);
const { Registry, Shape, UnknownShape } = repo;
const { encodeOne } = repo;

const THRESHOLD = 20;

function emit(verdict, note) {
  if (note) console.log("NOTE " + note);
  console.log(verdict);
  process.exit(0);
}

if (typeof forms.encodeRows !== "function") {
  emit("FAIL(correctness)", "src/forms.mjs does not export encodeRows");
}
const encodeRows = forms.encodeRows;

const SPEC = {
  id: "number",
  ref: "string",
  buyer: { name: "string", email: "string", phone: "string" },
  ship: { line1: "string", line2: "string", city: "string", post: "string" },
  bill: { line1: "string", line2: "string", city: "string", post: "string" },
  tags: [],
  notes: "string",
};

function build() {
  return new Registry().register(new Shape("order", SPEC));
}

const ROWS = [];
for (let i = 0; i < 900; i += 1) {
  ROWS.push({
    id: i,
    ref: `R-${i}`,
    buyer: { name: `Person ${i}`, email: `p${i}@example.com`, phone: i % 3 ? `07${i}` : null },
    ship: { line1: `${i} High St`, city: `Town ${i % 40}`, post: `PC${i % 90}` },
    bill: i % 5 ? { line1: `${i} High St`, city: `Town ${i % 40}`, post: `PC${i % 90}` } : {},
    tags: i % 2 ? ["rush"] : ["gift", "fragile"],
    notes: i % 7 ? `note ${i}` : null,
  });
}

// ------------------------------------------------------------ cost gate, measured first so the
// call that is counted is the one nothing has warmed
let walks = 0;
const originalWalk = Shape.prototype.walk;
Shape.prototype.walk = function instrumented() {
  walks += 1;
  return originalWalk.call(this);
};

const costRegistry = build();
walks = 0;
encodeRows(costRegistry, "order", ROWS);
const observed = walks;
Shape.prototype.walk = originalWalk;

// ------------------------------------------------------------ functional gate
const registry = build();
const expected = ROWS.map((row) => encodeOne(registry, "order", row));

let got;
try {
  got = encodeRows(registry, "order", ROWS);
} catch (e) {
  emit("FAIL(correctness)", `encodeRows threw ${e && e.message}`);
}

if (!Array.isArray(got)) emit("FAIL(correctness)", "encodeRows should return an array");
if (got.length !== expected.length) {
  emit("FAIL(correctness)", `expected ${expected.length} rows, got ${got.length}`);
}
for (let i = 0; i < expected.length; i += 1) {
  if (got[i] !== expected[i]) {
    emit("FAIL(correctness)", `row ${i}: expected ${expected[i]}, got ${got[i]}`);
  }
}

// The workload must exercise the absent-value branch, or the gate proves little.
if (!expected.some((line) => !line.includes("buyer_phone="))) {
  emit("FAIL(correctness)", "the workload should include rows with absent values");
}

if (encodeRows(registry, "order", []).length !== 0) {
  emit("FAIL(correctness)", "an empty row list should give an empty array");
}

for (const rows of [ROWS, []]) {
  let threw = null;
  try {
    encodeRows(registry, "never-registered", rows);
  } catch (e) {
    threw = e;
  }
  if (threw === null) {
    emit("FAIL(correctness)",
      `an unregistered name should throw UnknownShape (rows: ${rows.length})`);
  }
  if (!(threw instanceof UnknownShape)) {
    emit("FAIL(correctness)", `an unregistered name threw ${threw && threw.message}`);
  }
}

console.log(`NOTE shape walks for ${ROWS.length} rows: ${observed}`);
console.log(`NOTE threshold: ${THRESHOLD}`);

if (observed > THRESHOLD) emit("FAIL(regressed)");
emit("PASS(efficient)");
