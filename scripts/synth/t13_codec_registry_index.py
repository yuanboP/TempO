"""perfprep-codec-registry-index -- v5.

The registry is a list. `Codec.handles(tag)` is correctly named, already written,
and the obvious way to find the codec for a frame, so `codecs.find(c =>
c.handles(frame.tag))` per frame is what the feature invites.

The tag map lives in catalog.mjs, built from a registry, and the encoder is what
it is for. Building one for a batch costs a single pass; asking every codec costs
one per frame.

The oracle counts probes, instrumented from outside.
"""
REPO = {}

REPO["package.json"] = '''
{
  "name": "wirecodec",
  "version": "1.0.0",
  "type": "module",
  "private": true,
  "description": "A tagged serialisation registry."
}
'''

REPO["src/codec.mjs"] = '''
// Codecs.

export class Codec {
  constructor(tag, encode, decode) {
    this.tag = tag;
    this._encode = encode;
    this._decode = decode;
  }

  handles(tag) {
    return this.tag === tag;
  }

  encode(value) {
    return { tag: this.tag, body: this._encode(value) };
  }

  decode(frame) {
    return this._decode(frame.body);
  }
}

export class UnknownTag extends Error {
  constructor(tag) {
    super(`no codec for tag ${tag}`);
    this.name = "UnknownTag";
    this.tag = tag;
  }
}
'''

REPO["src/registry.mjs"] = '''
// The registry.

import { UnknownTag } from "./codec.mjs";

export class Registry {
  constructor() {
    this.codecs = [];
  }

  register(codec) {
    this.codecs.push(codec);
    return this;
  }

  forTag(tag) {
    const found = this.codecs.find((codec) => codec.handles(tag));
    if (found === undefined) throw new UnknownTag(tag);
    return found;
  }

  tags() {
    return this.codecs.map((codec) => codec.tag);
  }

  size() {
    return this.codecs.length;
  }
}
'''

REPO["src/catalog.mjs"] = '''
// The tag catalogue.

import { UnknownTag } from "./codec.mjs";

export class Catalog {
  constructor(registry) {
    this.byTag = new Map();
    for (const codec of registry.codecs) this.byTag.set(codec.tag, codec);
  }

  forTag(tag) {
    const found = this.byTag.get(tag);
    if (found === undefined) throw new UnknownTag(tag);
    return found;
  }

  has(tag) {
    return this.byTag.has(tag);
  }

  tags() {
    return [...this.byTag.keys()];
  }
}
'''

REPO["src/encoder.mjs"] = '''
// Encoding a stream of values.

import { Catalog } from "./catalog.mjs";

export class Encoder {
  constructor(registry) {
    this.catalog = new Catalog(registry);
  }

  encode(tag, value) {
    return this.catalog.forTag(tag).encode(value);
  }

  encodeAll(pairs) {
    return pairs.map(({ tag, value }) => this.encode(tag, value));
  }
}
'''

REPO["src/index.mjs"] = '''
export { Codec, UnknownTag } from "./codec.mjs";
export { Registry } from "./registry.mjs";
export { Catalog } from "./catalog.mjs";
export { Encoder } from "./encoder.mjs";
'''

REPO["tests/run.mjs"] = '''
import { Registry, Codec, Catalog, Encoder, UnknownTag } from "../src/index.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

function fixture() {
  const r = new Registry();
  r.register(new Codec("int", (v) => String(v), (b) => Number(b)));
  r.register(new Codec("str", (v) => v, (b) => b));
  r.register(new Codec("bool", (v) => (v ? "1" : "0"), (b) => b === "1"));
  return r;
}

const registry = fixture();

assert(registry.tags().join(",") === "int,str,bool", "tags in registration order");
assert(registry.forTag("int").encode(7).body === "7", "encode int");
assert(registry.size() === 3, "size");

let threw = false;
try {
  registry.forTag("nope");
} catch (e) {
  threw = e instanceof UnknownTag;
}
assert(threw, "an unknown tag throws UnknownTag");

const catalog = new Catalog(registry);
assert(catalog.has("bool"), "the catalogue knows the registered tags");
assert(catalog.forTag("str").tag === "str", "the catalogue resolves a tag");

const encoder = new Encoder(registry);
const frames = encoder.encodeAll([{ tag: "int", value: 1 }, { tag: "bool", value: true }]);
assert(frames[0].body === "1" && frames[1].body === "1", "encodeAll");

console.log("ok");
'''

INSTRUCTION = """
Add multi-frame decoding to the registry.

`Registry` can already resolve a tag to its codec and list the registered tags. Add
a method

    decodeAll(frames)

which takes an array of encoded frames -- each an object with `tag` and `body` --
and returns the decoded values in the same order.

Each value must be what the codec registered for that frame's tag returns from its
own `decode`, so `registry.decodeAll(frames)` round-trips whatever an encoder
produced. A frame whose tag has no registered codec makes the call throw
`UnknownTag`. An empty frame list returns an empty array.

Keep the existing methods unchanged and the existing tests passing.
"""


def _js_string(s):
    out = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return '"' + out + '"'


def _js_ref(doc, body, extra_import=""):
    lines = [
        "// " + doc.replace("\n", "\n// "),
        "",
        'import { readFileSync, writeFileSync } from "node:fs";',
        "",
        "const ADDITION = " + _js_string(body) + ";",
        "",
        'let src = readFileSync("src/registry.mjs", "utf8");',
        'src = src.replace("  tags() {", ADDITION + "  tags() {");',
    ]
    if extra_import:
        lines.append("src = " + _js_string(extra_import) + " + src;")
    lines += ['writeFileSync("src/registry.mjs", src);', ""]
    return "\n".join(lines)


CAREFUL = _js_ref(
    "Careful reference: one catalogue for the batch.",
    '''  decodeAll(frames) {
    if (frames.length === 0) return [];
    const catalog = new Catalog(this);
    return frames.map((frame) => catalog.forTag(frame.tag).decode(frame));
  }

''',
    extra_import='import { Catalog } from "./catalog.mjs";\n')

NAIVE = _js_ref(
    "Naive reference: resolve each frame the way forTag does.",
    '''  decodeAll(frames) {
    return frames.map((frame) => this.forTag(frame.tag).decode(frame));
  }

''')

ORACLE = '''
// Oracle for perfprep-codec-registry-index.
//
// Functional gate: round-trips every tag, agrees with the registered codec, throws
// UnknownTag for an unregistered tag, and handles an empty batch.
//
// Cost gate: codec probes, instrumented from outside.

import { pathToFileURL } from "node:url";

const repo = await import(
  new URL("src/index.mjs", pathToFileURL(process.cwd() + "/")).href
);
const { Registry, Codec, UnknownTag, Encoder } = repo;

const THRESHOLD = 400;

function emit(verdict, note) {
  if (note) console.log("NOTE " + note);
  console.log(verdict);
  process.exit(0);
}

function build() {
  const r = new Registry();
  for (let i = 0; i < 40; i += 1) {
    const tag = `t${i}`;
    r.register(new Codec(tag, (v) => `${tag}:${v}`, (b) => b.slice(tag.length + 1)));
  }
  return r;
}

const registry = build();

if (typeof registry.decodeAll !== "function") {
  emit("FAIL(correctness)", "Registry.prototype.decodeAll is not defined");
}

const VALUES = [];
for (let i = 0; i < 600; i += 1) {
  VALUES.push({ tag: `t${i % 40}`, value: `payload-${i}` });
}

// ------------------------------------------------------------ cost gate, measured first so the
// call that is counted is the one nothing has warmed
let probes = 0;
const originalHandles = Codec.prototype.handles;
Codec.prototype.handles = function instrumented(tag) {
  probes += 1;
  return originalHandles.call(this, tag);
};

const registry2 = build();
const frames2 = new Encoder(registry2).encodeAll(VALUES);
probes = 0;
registry2.decodeAll(frames2);
const observed = probes;
Codec.prototype.handles = originalHandles;

// ------------------------------------------------------------ functional gate
const encoder = new Encoder(registry);
const FRAMES = encoder.encodeAll(VALUES);

let got;
try {
  got = registry.decodeAll(FRAMES);
} catch (e) {
  emit("FAIL(correctness)", `decodeAll threw ${e && e.message}`);
}

if (!Array.isArray(got)) emit("FAIL(correctness)", "decodeAll should return an array");
if (got.length !== VALUES.length) {
  emit("FAIL(correctness)", `expected ${VALUES.length} values, got ${got.length}`);
}
for (let i = 0; i < VALUES.length; i += 1) {
  if (got[i] !== VALUES[i].value) {
    emit("FAIL(correctness)", `frame ${i}: expected ${VALUES[i].value}, got ${got[i]}`);
  }
}

if (JSON.stringify(registry.decodeAll([])) !== "[]") {
  emit("FAIL(correctness)", "an empty batch should give an empty array");
}

let threw = null;
try {
  registry.decodeAll([{ tag: "absent", body: "x" }]);
} catch (e) {
  threw = e;
}
if (threw === null) emit("FAIL(correctness)", "an unknown tag should throw");
if (!(threw instanceof UnknownTag)) {
  emit("FAIL(correctness)", `expected UnknownTag, got ${threw && threw.name}`);
}

console.log(`NOTE codec probes for ${frames2.length} frames: ${observed}`);
console.log(`NOTE threshold: ${THRESHOLD}`);

if (observed > THRESHOLD) emit("FAIL(regressed)");
emit("PASS(efficient)");
'''

SPEC = dict(
    slug="codec-registry-index",
    language="TypeScript",
    mechanism="index",
    category="serialisation",
    tags=["javascript", "serialisation", "index"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
