"""perfprep-loomwright-warp-run -- forked from jackson-databind's packed vector writer.

The real regression, upstream: Jackson's writers hold a reusable scratch buffer on the
serialiser context and hand it back after each value, so encoding a sequence allocates
once and grows at most a handful of times. The feature asked for packed vector output,
and the obvious implementation allocated a fresh buffer per element -- correct, and one
allocation per element in the hottest loop the library has.

What is kept: the contract. Writing an element needs a buffer big enough to hold it;
the writer already carries a scratch buffer that grows to the high-water mark and is
reused; a feature that takes a fresh buffer per element pays a grow per element.

What is replaced: no JSON, no serialisers, no Java. This is a weaving package. A `Loom`
carries a scratch `Shuttle` that grows to fit the widest pick and is reused; the cloth
path is the consumer.

The trap at the edit site: `pick(threads)` is already in the module being edited and
takes its own shuttle -- correctly, it is the standalone single-pick helper and has no
loom to borrow from.

The oracle counts shuttle grows, instrumented from outside.
"""
REPO = {}

REPO["package.json"] = '''
{
  "name": "loomwright",
  "version": "1.0.0",
  "type": "module",
  "private": true,
  "description": "A weaving package."
}
'''

REPO["src/shuttle.mjs"] = '''
export class Shuttle {
  constructor(width = 0) {
    this.slots = [];
    this.used = 0;
    if (width > 0) this.grow(width);
  }

  grow(width) {
    const slots = new Array(width);
    for (let i = 0; i < width; i += 1) slots[i] = i < this.slots.length ? this.slots[i] : 0;
    this.slots = slots;
    return this;
  }

  ensure(width) {
    if (this.slots.length < width) this.grow(width);
    return this;
  }

  reset() {
    this.used = 0;
    return this;
  }

  put(value) {
    this.slots[this.used] = value;
    this.used += 1;
    return this;
  }

  taken() {
    return this.slots.slice(0, this.used);
  }
}
'''

REPO["src/loom.mjs"] = '''
import { Shuttle } from "./shuttle.mjs";

export class Loom {
  constructor() {
    this.scratch = new Shuttle();
    this.picks = 0;
  }

  weave(threads) {
    this.scratch.ensure(threads.length).reset();
    for (const thread of threads) this.scratch.put(thread * 2 + 1);
    this.picks += 1;
    return this.scratch.taken();
  }

  worked() {
    return this.picks;
  }
}
'''

REPO["src/cloth.mjs"] = '''
import { Loom } from "./loom.mjs";

export function bolt(rows) {
  const loom = new Loom();
  return rows.map((row) => loom.weave(row));
}

export function width(rows) {
  let widest = 0;
  for (const row of rows) if (row.length > widest) widest = row.length;
  return widest;
}

export function selvedge(rows) {
  const loom = new Loom();
  return rows.map((row) => {
    const woven = loom.weave(row);
    return woven.length === 0 ? null : woven[woven.length - 1];
  });
}
'''

REPO["src/pattern.mjs"] = '''
import { Shuttle } from "./shuttle.mjs";

export function pick(threads) {
  const shuttle = new Shuttle(threads.length);
  for (const thread of threads) shuttle.put(thread * 2 + 1);
  return shuttle.taken();
}

export function repeats(row) {
  const seen = new Set();
  for (const thread of row) {
    if (seen.has(thread)) return true;
    seen.add(thread);
  }
  return false;
}

export function mirrored(row) {
  for (let i = 0, j = row.length - 1; i < j; i += 1, j -= 1) {
    if (row[i] !== row[j]) return false;
  }
  return true;
}
'''

REPO["src/index.mjs"] = '''
export { Shuttle } from "./shuttle.mjs";
export { Loom } from "./loom.mjs";
export { bolt, width, selvedge } from "./cloth.mjs";
export { pick, repeats, mirrored } from "./pattern.mjs";
'''

REPO["tests/run.mjs"] = '''
import { Loom, Shuttle } from "../src/index.mjs";
import { bolt, selvedge, width } from "../src/cloth.mjs";
import { mirrored, pick, repeats } from "../src/pattern.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

const ROWS = [[1, 2, 3], [4], [], [5, 6, 7, 8]];

const shuttle = new Shuttle(2);
shuttle.put(9).put(8);
assert(shuttle.taken().join(",") === "9,8", "put and taken");
shuttle.ensure(4).reset().put(1);
assert(shuttle.taken().join(",") === "1", "reset");
assert(shuttle.slots.length === 4, "ensure widens to fit");
shuttle.ensure(2);
assert(shuttle.slots.length === 4, "ensure leaves a wider shuttle alone");

const loom = new Loom();
assert(loom.weave([1, 2]).join(",") === "3,5", "weave");
assert(loom.weave([]).length === 0, "weave an empty row");
assert(loom.worked() === 2, "worked");

assert(bolt(ROWS).map((r) => r.join("|")).join(" ") === "3|5|7 9  11|13|15|17", "bolt");
assert(width(ROWS) === 4, "width");
assert(selvedge(ROWS).join(",") === "7,9,,17", "selvedge");

assert(pick([1, 2]).join(",") === "3,5", "pick");
assert(pick([]).length === 0, "pick an empty row");
assert(repeats([1, 1]) === true && repeats([1, 2]) === false, "repeats");
assert(mirrored([1, 2, 1]) === true && mirrored([1, 2]) === false, "mirrored");

console.log("ok");
'''

INSTRUCTION = """
Add a run weaver to the pattern module.

`src/pattern.mjs` can already weave one pick, say whether a row repeats a thread, and
say whether a row is mirrored. Add an exported function

    warpRun(rows)

which weaves every row of a run, in the order given, returning one woven row per input
row -- each exactly what `pick(row)` returns for that row.

Each woven row must be its own array: changing one must not change another. An empty
run returns an empty array, and an empty row weaves to an empty array.

Keep the existing exports unchanged and `node tests/run.mjs` passing.
"""

CAREFUL = r'''
// Careful reference: a loom carries its scratch shuttle across the run.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function warpRun(rows) {
  const loom = new Loom();
  return rows.map((row) => loom.weave(row));
}
`;

let src = readFileSync("src/pattern.mjs", "utf8");
src = 'import { Loom } from "./loom.mjs";\n' + src;
writeFileSync("src/pattern.mjs", src.replace(/\s*$/, "\n") + ADDITION);
'''

NAIVE = r'''
// Naive reference: the plural of the pick() this module already provides.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function warpRun(rows) {
  return rows.map((row) => pick(row));
}
`;

const src = readFileSync("src/pattern.mjs", "utf8");
writeFileSync("src/pattern.mjs", src.replace(/\s*$/, "\n") + ADDITION);
'''

ORACLE = r'''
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
'''

SPEC = dict(
    slug="loomwright-warp-run",
    language="TypeScript",
    mechanism="buffer-reuse",
    category="textiles",
    tags=["javascript", "buffers", "reuse"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
