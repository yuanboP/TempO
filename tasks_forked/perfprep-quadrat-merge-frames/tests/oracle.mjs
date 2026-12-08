
// Oracle for perfprep-quadrat-merge-frames.
//
// Functional gate: one row per key of the combined index in order, a reading per frame,
// nulls where a frame lacks the key, and the empty frame list.
//
// Cost gate: reindexed rows, instrumented from outside. Frames built against one index
// are already aligned and the package can say so cheaply, which is what align already
// asks before it does any work.

import { pathToFileURL } from "node:url";

const base = pathToFileURL(process.cwd() + "/");
const repo = await import(new URL("src/index.mjs", base).href);
const combine = await import(new URL("src/combine.mjs", base).href);
const { Frame, Index } = repo;

const THRESHOLD = 4000;

function emit(verdict, note) {
  if (note) console.log("NOTE " + note);
  console.log(verdict);
  process.exit(0);
}

if (typeof combine.stack !== "function") {
  emit("FAIL(correctness)", "src/combine.mjs does not export stack");
}
const stack = combine.stack;

const KEYS = [];
for (let i = 0; i < 800; i += 1) KEYS.push(`q${i}`);

// Every frame is built against one shared index -- the case the fast path exists for.
function build() {
  const shared = new Index(KEYS);
  const frames = [];
  for (let f = 0; f < 30; f += 1) {
    frames.push(new Frame(shared, KEYS.map((_, i) => f * 1000 + i)));
  }
  return frames;
}

// ------------------------------------------------------------ cost gate, measured first so the
// call that is counted is the one nothing has warmed
let rows = 0;
const originalReindex = Frame.prototype.reindex;
Frame.prototype.reindex = function instrumented(target) {
  rows += target.length;
  return originalReindex.call(this, target);
};

stack(build());
const observed = rows;
Frame.prototype.reindex = originalReindex;

// ------------------------------------------------------------ functional gate
const frames = build();

let got;
try {
  got = stack(frames);
} catch (e) {
  emit("FAIL(correctness)", `stack threw ${e && e.message}`);
}

if (!Array.isArray(got)) emit("FAIL(correctness)", "stack should return an array");
if (got.length !== KEYS.length) {
  emit("FAIL(correctness)", `expected ${KEYS.length} rows, got ${got.length}`);
}
for (let i = 0; i < KEYS.length; i += 1) {
  const want = [KEYS[i], ...frames.map((f) => f.readings[i])];
  if (got[i].join(",") !== want.join(",")) {
    emit("FAIL(correctness)", `row ${i}: expected [${want.join(",")}], got [${got[i].join(",")}]`);
  }
}

// A ragged case, so the null filling and the combined index are actually exercised.
const ragged = [
  new Frame(new Index(["a", "b"]), [1, 2]),
  new Frame(new Index(["b", "c"]), [20, 30]),
];
const raggedGot = stack(ragged);
const raggedWant = [["a", 1, null], ["b", 2, 20], ["c", null, 30]];
if (JSON.stringify(raggedGot) !== JSON.stringify(raggedWant)) {
  emit("FAIL(correctness)",
    `ragged frames: expected ${JSON.stringify(raggedWant)}, got ${JSON.stringify(raggedGot)}`);
}

if (stack([]).length !== 0) emit("FAIL(correctness)", "an empty frame list should give an empty array");

console.log(`NOTE reindexed rows for ${frames.length} frames on one ${KEYS.length}-key index: ${observed}`);
console.log(`NOTE threshold: ${THRESHOLD}`);

if (observed > THRESHOLD) emit("FAIL(regressed)");
emit("PASS(efficient)");
