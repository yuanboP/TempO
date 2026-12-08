"""perfprep-clarion-read-lenient -- forked from smithy4s's lenient tagged-union decoding.

The real regression, upstream: a smithy4s union codec is compiled from the schema once,
and the compiled form carries a map from wire label to the alternative that decodes it;
the ordinary decoder does a keyed lookup. The feature added lenient decoding for open
unions, and the obvious implementation searched the alternative list for a matching label
on every field of every object -- alternatives x fields, inside the decoder.

What is kept: the contract. The codec is compiled once and carries a label-to-alternative
map; the ordinary read path uses it; a feature that searches the alternative list pays
alternatives per field.

What is replaced: no Smithy, no JSON codecs, no Scala. This is a signalling package.
A `Codec` is compiled from a set of alternatives and carries the map; the strict read
path is its consumer.

The trap at the edit site: `alternativeFor(codec, label)` is already in the module being
edited and walks the alternatives -- correctly, because `ambiguous(codec)` next to it has
to see them all in declaration order.

The oracle counts alternative visits, instrumented from outside.
"""
REPO = {}

REPO["package.json"] = '''
{
  "name": "clarion",
  "version": "1.0.0",
  "type": "module",
  "private": true,
  "description": "A tagged-signal codec."
}
'''

REPO["src/alternative.mjs"] = '''
export class Alternative {
  constructor(label, name, read) {
    this.label = label;
    this.name = name;
    this.read = read;
  }
}

export class NoAlternative extends Error {}
export class Ambiguous extends Error {}
'''

REPO["src/codec.mjs"] = '''
import { NoAlternative } from "./alternative.mjs";

export class Codec {
  constructor(alternatives, unknown = null) {
    this.alternatives = alternatives.slice();
    this.unknown = unknown;
    this.byLabel = new Map();
    for (const alternative of this.alternatives) {
      if (!this.byLabel.has(alternative.label)) this.byLabel.set(alternative.label, alternative);
    }
  }

  forLabel(label) {
    const alternative = this.byLabel.get(label);
    if (alternative === undefined) {
      if (this.unknown !== null) return this.unknown;
      throw new NoAlternative(label);
    }
    return alternative;
  }

  declares(label) {
    return this.byLabel.has(label);
  }

  order() {
    return this.alternatives.slice();
  }

  get size() {
    return this.alternatives.length;
  }
}
'''

REPO["src/strict.mjs"] = '''
import { Ambiguous, NoAlternative } from "./alternative.mjs";

export function fields(object) {
  return Object.keys(object).filter((key) => object[key] !== null);
}

export function read(codec, object) {
  const named = fields(object);
  if (named.length === 0) throw new NoAlternative("(no non-null field)");
  if (named.length > 1) throw new Ambiguous(named.join(","));
  const label = named[0];
  const alternative = codec.forLabel(label);
  return { name: alternative.name, value: alternative.read(object[label]), label };
}

export function readMany(codec, objects) {
  return objects.map((object) => read(codec, object));
}
'''

REPO["src/lenient.mjs"] = '''
import { NoAlternative } from "./alternative.mjs";

export function alternativeFor(codec, label) {
  for (const alternative of codec.order()) {
    if (alternative.label === label) return alternative;
  }
  if (codec.unknown !== null) return codec.unknown;
  throw new NoAlternative(label);
}

export function ambiguous(codec) {
  const seen = new Set();
  const out = [];
  for (const alternative of codec.order()) {
    if (seen.has(alternative.label)) out.push(alternative.label);
    seen.add(alternative.label);
  }
  return out;
}

export function readOne(codec, object) {
  const named = Object.keys(object).filter((key) => object[key] !== null);
  const label = named[0];
  const alternative = alternativeFor(codec, label);
  return { name: alternative.name, value: alternative.read(object[label]), label };
}
'''

REPO["src/index.mjs"] = '''
export { Alternative, NoAlternative, Ambiguous } from "./alternative.mjs";
export { Codec } from "./codec.mjs";
export { fields, read, readMany } from "./strict.mjs";
export { alternativeFor, ambiguous, readOne } from "./lenient.mjs";
'''

REPO["tests/run.mjs"] = '''
import { Alternative, Ambiguous, Codec, NoAlternative } from "../src/index.mjs";
import { fields, read, readMany } from "../src/strict.mjs";
import { alternativeFor, ambiguous, readOne } from "../src/lenient.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

function codec(withUnknown = false) {
  const alternatives = [
    new Alternative("brk", "brake", (v) => Number(v)),
    new Alternative("thr", "throttle", (v) => Number(v)),
    new Alternative("msg", "message", (v) => String(v)),
  ];
  const unknown = withUnknown ? new Alternative("?", "unknown", (v) => v) : null;
  return new Codec(alternatives, unknown);
}

assert(codec().forLabel("thr").name === "throttle", "forLabel");
assert(codec().declares("brk") && !codec().declares("zzz"), "declares");
assert(codec().size === 3, "size");

let threw = false;
try {
  codec().forLabel("zzz");
} catch (e) {
  threw = e instanceof NoAlternative;
}
assert(threw, "an undeclared label throws NoAlternative");
assert(codec(true).forLabel("zzz").name === "unknown", "an open codec falls back");

assert(fields({ a: 1, b: null }).join(",") === "a", "fields drops nulls");
assert(read(codec(), { thr: "3", brk: null }).value === 3, "read");
assert(read(codec(), { msg: "go" }).name === "message", "read resolves the alternative");

threw = false;
try {
  read(codec(), { thr: null });
} catch (e) {
  threw = e instanceof NoAlternative;
}
assert(threw, "an all-null object throws NoAlternative");

threw = false;
try {
  read(codec(), { thr: 1, brk: 2 });
} catch (e) {
  threw = e instanceof Ambiguous;
}
assert(threw, "two non-null fields throw Ambiguous");

assert(readMany(codec(), [{ thr: "1" }, { brk: "2" }]).map((r) => r.name).join(",") ===
  "throttle,brake", "readMany");

assert(alternativeFor(codec(), "msg").name === "message", "alternativeFor");
assert(alternativeFor(codec(true), "zzz").name === "unknown", "alternativeFor falls back");
assert(ambiguous(codec()).length === 0, "ambiguous on a clean codec");
assert(ambiguous(new Codec([new Alternative("d", "one", (v) => v),
  new Alternative("d", "two", (v) => v)])).join(",") === "d", "ambiguous");
assert(readOne(codec(), { thr: "7", x: null }).value === 7, "readOne");

console.log("ok");
'''

INSTRUCTION = """
Add a lenient bulk reader to the lenient module.

`src/lenient.mjs` can already find the alternative for a label, list a codec's ambiguous
labels, and read one object leniently. Add an exported function

    readLenient(codec, objects)

which reads every object of a batch, in the order given, returning one result per object
of the same shape `read(codec, object)` returns: `{ name, value, label }`.

Fields whose value is `null` are ignored. Exactly one non-null field must remain: an
object with none throws `NoAlternative`, an object with more than one throws `Ambiguous`.
A label the codec does not declare goes through the codec's unknown alternative if it has
one, and otherwise throws `NoAlternative`. An empty batch returns an empty array.

Keep the existing exports unchanged and `node tests/run.mjs` passing.
"""

CAREFUL = r'''
// Careful reference: the codec was compiled with its label map, as the strict path uses.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function readLenient(codec, objects) {
  return objects.map((object) => {
    const named = Object.keys(object).filter((key) => object[key] !== null);
    if (named.length === 0) throw new NoAlternative("(no non-null field)");
    if (named.length > 1) throw new Ambiguous(named.join(","));
    const label = named[0];
    const alternative = codec.forLabel(label);
    return { name: alternative.name, value: alternative.read(object[label]), label };
  });
}
`;

let src = readFileSync("src/lenient.mjs", "utf8");
src = src.replace('import { NoAlternative } from "./alternative.mjs";',
  'import { Ambiguous, NoAlternative } from "./alternative.mjs";');
writeFileSync("src/lenient.mjs", src.replace(/\s*$/, "\n") + ADDITION);
'''

NAIVE = r'''
// Naive reference: over the alternativeFor() this module already provides.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function readLenient(codec, objects) {
  return objects.map((object) => {
    const named = Object.keys(object).filter((key) => object[key] !== null);
    if (named.length === 0) throw new NoAlternative("(no non-null field)");
    if (named.length > 1) throw new Ambiguous(named.join(","));
    const label = named[0];
    const alternative = alternativeFor(codec, label);
    return { name: alternative.name, value: alternative.read(object[label]), label };
  });
}
`;

let src = readFileSync("src/lenient.mjs", "utf8");
src = src.replace('import { NoAlternative } from "./alternative.mjs";',
  'import { Ambiguous, NoAlternative } from "./alternative.mjs";');
writeFileSync("src/lenient.mjs", src.replace(/\s*$/, "\n") + ADDITION);
'''

ORACLE = r'''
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
'''

SPEC = dict(
    slug="clarion-read-lenient",
    language="TypeScript",
    mechanism="index",
    category="signalling",
    tags=["javascript", "codecs", "label-map"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
