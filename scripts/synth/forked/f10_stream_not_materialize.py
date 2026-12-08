"""perfprep-spoolkit-level-counts -- forked from Boost.JSON's streaming parse.

The real regression, upstream: Boost.JSON exposes an incremental SAX-style handler so
a document can be inspected while it is read, without building a value tree. The
existing validation path uses it. A later feature (reporting struct members the target
type does not declare) parsed the whole document into a `value` and walked the
resulting tree, materialising everything to answer a question the streaming handler
was already positioned to answer.

What is kept: the contract. A source can be consumed as a stream or materialised into
an owned collection; materialising copies every element; an existing consumer streams;
a feature that materialises pays a copy per element for a question streaming answers
for free.

What is replaced: no JSON, no parsers, no C++. This is a log-spool package. A `Spool`
streams records to a visitor, or materialises an owned array the caller may keep and
mutate. The summary path is the streaming consumer.

The trap at the edit site: `records(spool)` is already in the module being edited and
materialises -- correctly, because it hands the caller an array they own.

The oracle counts record copies, instrumented from outside.
"""
REPO = {}

REPO["package.json"] = '''
{
  "name": "spoolkit",
  "version": "1.0.0",
  "type": "module",
  "private": true,
  "description": "A log-spool reader."
}
'''

REPO["src/record.mjs"] = '''
export class Record {
  constructor(at, level, source, message, tags = {}) {
    this.at = at;
    this.level = level;
    this.source = source;
    this.message = message;
    this.tags = tags;
  }

  copy() {
    const tags = {};
    for (const key of Object.keys(this.tags).sort()) tags[key] = this.tags[key];
    return new Record(this.at, this.level, this.source, this.message, tags);
  }

  tagged(name) {
    return Object.prototype.hasOwnProperty.call(this.tags, name);
  }
}
'''

REPO["src/spool.mjs"] = '''
import { Record } from "./record.mjs";

export class EmptySpool extends Error {}

export class Spool {
  constructor(entries = []) {
    this.entries = entries.slice();
  }

  append(record) {
    this.entries.push(record);
    return this;
  }

  stream(visit) {
    for (const entry of this.entries) visit(entry);
    return this;
  }

  materialise() {
    return this.entries.map((entry) => entry.copy());
  }

  size() {
    return this.entries.length;
  }

  first() {
    if (this.entries.length === 0) throw new EmptySpool("the spool holds nothing");
    return this.entries[0].copy();
  }
}
'''

REPO["src/summary.mjs"] = '''
export function summarise(spool) {
  let count = 0;
  let bytes = 0;
  spool.stream((r) => {
    count += 1;
    bytes += r.message.length;
  });
  return { count, bytes };
}

export function span(spool) {
  let lo = null;
  let hi = null;
  spool.stream((r) => {
    if (lo === null || r.at < lo) lo = r.at;
    if (hi === null || r.at > hi) hi = r.at;
  });
  return { from: lo, to: hi };
}

export function sources(spool) {
  const seen = [];
  spool.stream((r) => {
    if (!seen.includes(r.source)) seen.push(r.source);
  });
  return seen;
}
'''

REPO["src/report.mjs"] = '''
export function records(spool) {
  return spool.materialise();
}

export function firstOf(spool, level) {
  for (const record of records(spool)) {
    if (record.level === level) return record;
  }
  return null;
}

export function tail(spool, n) {
  const all = records(spool);
  return all.slice(Math.max(0, all.length - n));
}
'''

REPO["src/index.mjs"] = '''
export { Record } from "./record.mjs";
export { Spool, EmptySpool } from "./spool.mjs";
export { summarise, span, sources } from "./summary.mjs";
export { records, firstOf, tail } from "./report.mjs";
'''

REPO["tests/run.mjs"] = '''
import { Record, Spool, EmptySpool } from "../src/index.mjs";
import { sources, span, summarise } from "../src/summary.mjs";
import { firstOf, records, tail } from "../src/report.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

function fixture() {
  return new Spool([
    new Record(1, "info", "api", "started", { region: "eu" }),
    new Record(4, "warn", "api", "slow"),
    new Record(9, "info", "worker", "picked up"),
    new Record(11, "error", "worker", "gave up"),
  ]);
}

const spool = fixture();

assert(spool.size() === 4, "size");
assert(spool.first().message === "started", "first");
assert(summarise(spool).count === 4, "summarise counts");
assert(summarise(spool).bytes === "startedslowpicked upgave up".length, "summarise bytes");
assert(span(spool).from === 1 && span(spool).to === 11, "span");
assert(sources(spool).join(",") === "api,worker", "sources in first-seen order");

assert(records(spool).length === 4, "records");
assert(records(spool)[0] !== spool.entries[0], "records hands back its own records");
assert(firstOf(spool, "warn").message === "slow", "firstOf");
assert(firstOf(spool, "debug") === null, "firstOf missing");
assert(tail(spool, 2).map((r) => r.message).join(",") === "picked up,gave up", "tail");

let threw = false;
try {
  new Spool().first();
} catch (e) {
  threw = e instanceof EmptySpool;
}
assert(threw, "an empty spool throws EmptySpool");

console.log("ok");
'''

INSTRUCTION = """
Add a level breakdown to the report module.

`src/report.mjs` can already hand back a spool's records, find the first record at a
level, and take the tail of a spool. Add an exported function

    levelCounts(spool)

which returns a plain object mapping each level that appears in the spool to how many
records carry that level.

Levels appear in the returned object in the order they are first seen in the spool. A
spool holding nothing gives an empty object.

Keep the existing exports unchanged and `node tests/run.mjs` passing.
"""

CAREFUL = r'''
// Careful reference: the spool streams, the way the summary path reads it.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function levelCounts(spool) {
  const out = {};
  spool.stream((record) => {
    out[record.level] = (out[record.level] || 0) + 1;
  });
  return out;
}
`;

const src = readFileSync("src/report.mjs", "utf8");
writeFileSync("src/report.mjs", src.replace(/\s*$/, "\n") + ADDITION);
'''

NAIVE = r'''
// Naive reference: over the records() this module already provides.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function levelCounts(spool) {
  const out = {};
  for (const record of records(spool)) {
    out[record.level] = (out[record.level] || 0) + 1;
  }
  return out;
}
`;

const src = readFileSync("src/report.mjs", "utf8");
writeFileSync("src/report.mjs", src.replace(/\s*$/, "\n") + ADDITION);
'''

ORACLE = r'''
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
'''

SPEC = dict(
    slug="spoolkit-level-counts",
    language="TypeScript",
    mechanism="streaming",
    category="observability",
    tags=["javascript", "streaming", "logs"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
