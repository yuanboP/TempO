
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
