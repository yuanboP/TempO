"""perfprep-quadrat-merge-frames -- forked from xarray-datatree's merge alignment.

The real regression, upstream: xarray's merge aligns the operands' indexes first, and
the datatree merge path checks whether the operands already share an index and skips the
alignment when they do -- the common case, because nodes of one tree are built against
one index. The feature merged datatree nodes and went through the general aligner every
time, reindexing arrays that were already in the same order.

What is kept: the contract. Aligning two frames is the expensive step, it is unnecessary
when the frames already share an index, the structure can say cheaply whether they do,
and the existing merge path asks first.

What is replaced: no arrays, no xarray, no labelled dimensions. This is a field-survey
package. A `Frame` carries readings against an index of quadrat names, `alignedWith` is
the cheap check, and the pairing path asks it.

The trap at the edit site: `pairUp(a, b)` is already in the module being edited and
aligns -- correctly, it is the general two-frame pairing and takes frames from anywhere.

The oracle counts reindexed rows, instrumented from outside.
"""
REPO = {}

REPO["package.json"] = '''
{
  "name": "quadrat",
  "version": "1.0.0",
  "type": "module",
  "private": true,
  "description": "A field-survey frame package."
}
'''

REPO["src/index-key.mjs"] = '''
export class Index {
  constructor(keys) {
    this.keys = keys.slice();
    this.at = new Map();
    this.keys.forEach((key, i) => {
      if (!this.at.has(key)) this.at.set(key, i);
    });
  }

  has(key) {
    return this.at.has(key);
  }

  position(key) {
    const i = this.at.get(key);
    return i === undefined ? -1 : i;
  }

  get length() {
    return this.keys.length;
  }

  sameAs(other) {
    if (this === other) return true;
    if (this.length !== other.length) return false;
    for (let i = 0; i < this.keys.length; i += 1) {
      if (this.keys[i] !== other.keys[i]) return false;
    }
    return true;
  }
}
'''

REPO["src/frame.mjs"] = '''
import { Index } from "./index-key.mjs";

export class ShapeMismatch extends Error {}

export class Frame {
  constructor(index, readings) {
    this.index = index instanceof Index ? index : new Index(index);
    if (readings.length !== this.index.length) {
      throw new ShapeMismatch(`${readings.length} readings for ${this.index.length} keys`);
    }
    this.readings = readings.slice();
  }

  alignedWith(other) {
    return this.index.sameAs(other.index);
  }

  reindex(target) {
    const out = new Array(target.length);
    for (let i = 0; i < target.keys.length; i += 1) {
      const at = this.index.position(target.keys[i]);
      out[i] = at < 0 ? null : this.readings[at];
    }
    return new Frame(target, out);
  }

  value(key) {
    const at = this.index.position(key);
    return at < 0 ? null : this.readings[at];
  }
}

export function unionIndex(a, b) {
  const keys = a.index.keys.slice();
  for (const key of b.index.keys) if (!a.index.has(key)) keys.push(key);
  return new Index(keys);
}
'''

REPO["src/merge.mjs"] = '''
import { unionIndex } from "./frame.mjs";

export function align(a, b) {
  if (a.alignedWith(b)) return [a, b];
  const target = unionIndex(a, b);
  return [a.reindex(target), b.reindex(target)];
}

export function merge(a, b, join) {
  const [left, right] = align(a, b);
  const readings = left.readings.map((value, i) => join(value, right.readings[i]));
  return new left.constructor(left.index, readings);
}

export function total(frames) {
  return frames.reduce((acc, frame) => merge(acc, frame, (x, y) => (x || 0) + (y || 0)));
}
'''

REPO["src/combine.mjs"] = '''
import { unionIndex } from "./frame.mjs";

export function pairUp(a, b) {
  const target = unionIndex(a, b);
  const left = a.reindex(target);
  const right = b.reindex(target);
  return target.keys.map((key, i) => [key, left.readings[i], right.readings[i]]);
}

export function common(a, b) {
  return a.index.keys.filter((key) => b.index.has(key));
}

export function widest(frames) {
  let best = null;
  for (const frame of frames) {
    if (best === null || frame.index.length > best.index.length) best = frame;
  }
  return best;
}
'''

REPO["src/index.mjs"] = '''
export { Index } from "./index-key.mjs";
export { Frame, ShapeMismatch, unionIndex } from "./frame.mjs";
export { align, merge, total } from "./merge.mjs";
export { pairUp, common, widest } from "./combine.mjs";
'''

REPO["tests/run.mjs"] = '''
import { Frame, Index, ShapeMismatch, unionIndex } from "../src/index.mjs";
import { align, merge, total } from "../src/merge.mjs";
import { common, pairUp, widest } from "../src/combine.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

const shared = new Index(["q1", "q2", "q3"]);
const a = new Frame(shared, [1, 2, 3]);
const b = new Frame(shared, [10, 20, 30]);
const odd = new Frame(new Index(["q2", "q9"]), [5, 6]);

assert(shared.position("q2") === 1, "position");
assert(shared.position("nope") === -1, "position of an absent key");
assert(shared.sameAs(new Index(["q1", "q2", "q3"])), "sameAs by value");
assert(!shared.sameAs(new Index(["q3", "q2", "q1"])), "order matters");

let threw = false;
try {
  new Frame(shared, [1]);
} catch (e) {
  threw = e instanceof ShapeMismatch;
}
assert(threw, "a short reading list throws ShapeMismatch");

assert(a.alignedWith(b), "frames on one index are aligned");
assert(!a.alignedWith(odd), "frames on different indexes are not");
assert(a.value("q2") === 2 && a.value("nope") === null, "value");

const [la, lb] = align(a, odd);
assert(la.index.keys.join(",") === "q1,q2,q3,q9", "align takes the union");
assert(lb.readings[0] === null, "a key the frame lacks reindexes to null");
assert(align(a, b)[0] === a, "already-aligned frames are handed back as they are");

assert(unionIndex(a, odd).keys.join(",") === "q1,q2,q3,q9", "unionIndex");
assert(merge(a, b, (x, y) => x + y).readings.join(",") === "11,22,33", "merge");
assert(total([a, b]).readings.join(",") === "11,22,33", "total");

assert(pairUp(a, b).length === 3, "pairUp");
assert(pairUp(a, b)[1].join(",") === "q2,2,20", "pairUp rows");
assert(common(a, odd).join(",") === "q2", "common");
assert(widest([a, odd]).index.length === 3, "widest");

console.log("ok");
'''

INSTRUCTION = """
Add a stack to the combine module.

`src/combine.mjs` can already pair two frames up, list the keys two frames share, and
pick the widest of a list. Add an exported function

    stack(frames)

which returns one row per key of the combined index, each row being the key followed by
that key's reading in every frame, in the order the frames were given:

    [key, reading in frames[0], reading in frames[1], ...]

The combined index is the keys of the first frame, then any key a later frame adds that
no earlier frame had. A frame that lacks a key contributes `null` for it. An empty frame
list returns an empty array.

Keep the existing exports unchanged and `node tests/run.mjs` passing.
"""

CAREFUL = r'''
// Careful reference: ask whether the frames already share an index, as align does.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function stack(frames) {
  if (frames.length === 0) return [];
  const keys = [];
  const seen = new Set();
  for (const frame of frames) {
    for (const key of frame.index.keys) {
      if (!seen.has(key)) {
        seen.add(key);
        keys.push(key);
      }
    }
  }
  const target = new Index(keys);
  const laid = frames.map((frame) => (frame.index.sameAs(target) ? frame : frame.reindex(target)));
  return target.keys.map((key, i) => [key, ...laid.map((frame) => frame.readings[i])]);
}
`;

let src = readFileSync("src/combine.mjs", "utf8");
src = 'import { Index } from "./index-key.mjs";\n' + src;
writeFileSync("src/combine.mjs", src.replace(/\s*$/, "\n") + ADDITION);
'''

NAIVE = r'''
// Naive reference: over the pairUp() this module already provides.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function stack(frames) {
  if (frames.length === 0) return [];
  let rows = frames[0].index.keys.map((key, i) => [key, frames[0].readings[i]]);
  for (let f = 1; f < frames.length; f += 1) {
    const paired = pairUp(frames[0], frames[f]);
    const seen = new Map(rows.map((row) => [row[0], row]));
    for (const [key, , right] of paired) {
      const row = seen.get(key);
      if (row) row.push(right);
      else {
        const fresh = [key, ...new Array(f).fill(null), right];
        rows.push(fresh);
        seen.set(key, fresh);
      }
    }
    for (const row of rows) if (row.length === f + 1) row.push(null);
  }
  return rows;
}
`;

const src = readFileSync("src/combine.mjs", "utf8");
writeFileSync("src/combine.mjs", src.replace(/\s*$/, "\n") + ADDITION);
'''

ORACLE = r'''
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
'''

SPEC = dict(
    slug="quadrat-merge-frames",
    language="TypeScript",
    mechanism="fast-path",
    category="field-survey",
    tags=["javascript", "alignment", "fast-path"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
