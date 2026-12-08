
// Oracle for perfprep-loomwright-warp-run.
//
// Functional gate: one woven row per input row in order, agreeing with the package's own
// single-pick weaver, rows not sharing storage, and the empty run.
//
// Cost gate: shuttle grows, instrumented from outside. A loom carries a scratch shuttle
// that grows to the widest pick and is reused, which is what the cloth path already does.

import { pathToFileURL } from "node:url";

const base = pathToFileURL(process.cwd() + "/");
const repo = await import(new URL("src/index.mjs", base).href);
const pattern = await import(new URL("src/pattern.mjs", base).href);
const { Shuttle, pick } = repo;

const THRESHOLD = 60;

function emit(verdict, note) {
  if (note) console.log("NOTE " + note);
  console.log(verdict);
  process.exit(0);
}

if (typeof pattern.warpRun !== "function") {
  emit("FAIL(correctness)", "src/pattern.mjs does not export warpRun");
}
const warpRun = pattern.warpRun;

const ROWS = [];
for (let i = 0; i < 1500; i += 1) {
  const width = i % 37 === 0 ? 0 : 1 + (i % 24);
  const row = [];
  for (let j = 0; j < width; j += 1) row.push((i * 31 + j) % 1000);
  ROWS.push(row);
}

// ------------------------------------------------------------ cost gate, measured first so the
// call that is counted is the one nothing has warmed
let grows = 0;
const originalGrow = Shuttle.prototype.grow;
Shuttle.prototype.grow = function instrumented(width) {
  grows += 1;
  return originalGrow.call(this, width);
};

warpRun(ROWS);
const observed = grows;
Shuttle.prototype.grow = originalGrow;

// ------------------------------------------------------------ functional gate
const expected = ROWS.map((row) => pick(row));

let got;
try {
  got = warpRun(ROWS);
} catch (e) {
  emit("FAIL(correctness)", `warpRun threw ${e && e.message}`);
}

if (!Array.isArray(got)) emit("FAIL(correctness)", "warpRun should return an array");
if (got.length !== expected.length) {
  emit("FAIL(correctness)", `expected ${expected.length} rows, got ${got.length}`);
}
for (let i = 0; i < expected.length; i += 1) {
  if (!Array.isArray(got[i])) emit("FAIL(correctness)", `row ${i} is not an array`);
  if (got[i].length !== expected[i].length || got[i].join(",") !== expected[i].join(",")) {
    emit("FAIL(correctness)",
      `row ${i}: expected [${expected[i].join(",")}], got [${got[i].join(",")}]`);
  }
}

// Each woven row must be its own array, or a reused scratch has leaked out.
const wide = got.findIndex((r) => r.length > 3);
const other = got.findIndex((r, i) => r.length > 3 && i !== wide);
if (wide >= 0 && other >= 0) {
  const before = got[other].join(",");
  got[wide][0] = -999;
  if (got[other].join(",") !== before || got[wide][0] !== -999) {
    emit("FAIL(correctness)", "woven rows should not share storage");
  }
}

if (warpRun([]).length !== 0) emit("FAIL(correctness)", "an empty run should give an empty array");
if (warpRun([[]])[0].length !== 0) emit("FAIL(correctness)", "an empty row should weave empty");

console.log(`NOTE shuttle grows for a ${ROWS.length}-row run: ${observed}`);
console.log(`NOTE threshold: ${THRESHOLD}`);

if (observed > THRESHOLD) emit("FAIL(regressed)");
emit("PASS(efficient)");
