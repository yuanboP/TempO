
// Oracle for perfprep-spoolkit-level-counts.
//
// Functional gate: one entry per level, counts correct, first-seen ordering, and the
// empty spool.
//
// Cost gate: record copies, instrumented from outside. A spool can be read as a
// stream, which is what the summary path already does.

import { pathToFileURL } from "node:url";

const base = pathToFileURL(process.cwd() + "/");
const repo = await import(new URL("src/index.mjs", base).href);
const report = await import(new URL("src/report.mjs", base).href);
const { Record, Spool } = repo;

const THRESHOLD = 50;

function emit(verdict, note) {
  if (note) console.log("NOTE " + note);
  console.log(verdict);
  process.exit(0);
}

if (typeof report.levelCounts !== "function") {
  emit("FAIL(correctness)", "src/report.mjs does not export levelCounts");
}
const levelCounts = report.levelCounts;

const LEVELS = ["info", "warn", "error", "debug", "trace"];

function build() {
  const spool = new Spool();
  for (let i = 0; i < 4000; i += 1) {
    spool.append(
      new Record(i, LEVELS[i % LEVELS.length], `src-${i % 12}`, `message number ${i}`, {
        region: `r${i % 4}`,
        shard: `s${i % 7}`,
      }),
    );
  }
  return spool;
}

// ------------------------------------------------------------ cost gate, measured first so the
// call that is counted is the one nothing has warmed
let copies = 0;
const originalCopy = Record.prototype.copy;
Record.prototype.copy = function instrumented() {
  copies += 1;
  return originalCopy.call(this);
};

const costSpool = build();
copies = 0;
levelCounts(costSpool);
const observed = copies;
Record.prototype.copy = originalCopy;

// ------------------------------------------------------------ functional gate
const spool = build();

const expected = {};
spool.stream((r) => {
  expected[r.level] = (expected[r.level] || 0) + 1;
});

let got;
try {
  got = levelCounts(spool);
} catch (e) {
  emit("FAIL(correctness)", `levelCounts threw ${e && e.message}`);
}

if (got === null || typeof got !== "object" || Array.isArray(got)) {
  emit("FAIL(correctness)", "levelCounts should return a plain object");
}

const wantKeys = Object.keys(expected);
const gotKeys = Object.keys(got);
if (gotKeys.length !== wantKeys.length) {
  emit("FAIL(correctness)", `expected ${wantKeys.length} levels, got ${gotKeys.length}`);
}
for (const level of wantKeys) {
  if (got[level] !== expected[level]) {
    emit("FAIL(correctness)", `${level}: expected ${expected[level]}, got ${got[level]}`);
  }
}
if (gotKeys.join(",") !== wantKeys.join(",")) {
  emit("FAIL(correctness)", `levels should be in first-seen order, got ${gotKeys.join(",")}`);
}

if (Object.keys(levelCounts(new Spool())).length !== 0) {
  emit("FAIL(correctness)", "an empty spool should give an empty object");
}

console.log(`NOTE record copies for a ${spool.size()}-record breakdown: ${observed}`);
console.log(`NOTE threshold: ${THRESHOLD}`);

if (observed > THRESHOLD) emit("FAIL(regressed)");
emit("PASS(efficient)");
