
// Oracle for perfprep-render-flush-batch.
//
// Functional gate: every property lands on its element with the last value written,
// the write count is returned, and the empty cases make no writes.
//
// Cost gate: paints, instrumented from outside.

import { pathToFileURL } from "node:url";

const repo = await import(
  new URL("src/index.mjs", pathToFileURL(process.cwd() + "/")).href
);
const { Renderer, Surface } = repo;

const THRESHOLD = 6;

function emit(verdict, note) {
  if (note) console.log("NOTE " + note);
  console.log(verdict);
  process.exit(0);
}

if (typeof repo.applyStyles !== "function") {
  emit("FAIL(correctness)", "applyStyles is not exported");
}
const { applyStyles } = repo;

const PROPERTIES = ["color", "margin", "padding", "border", "font", "opacity"];

function buildUpdates() {
  const updates = {};
  let writes = 0;
  for (let i = 0; i < 150; i += 1) {
    const styles = {};
    const count = 1 + (i % PROPERTIES.length);
    for (let p = 0; p < count; p += 1) {
      styles[PROPERTIES[p]] = `v${i}-${p}`;
      writes += 1;
    }
    if (i % 10 === 0) styles.color = `last${i}`;
    updates[`el${i}`] = styles;
  }
  updates.empty = {};
  return { updates, writes };
}

const { updates: UPDATES, writes: EXPECTED_WRITES } = buildUpdates();

// ------------------------------------------------------------ cost gate, measured first so the
// call that is counted is the one nothing has warmed
let paints = 0;
const originalCommit = Surface.prototype.commit;
Surface.prototype.commit = function instrumented(writes) {
  paints += 1;
  return originalCommit.call(this, writes);
};

const r4 = new Renderer(new Surface());
paints = 0;
applyStyles(r4, UPDATES);
r4.flush();
const observed = paints;
Surface.prototype.commit = originalCommit;

// ------------------------------------------------------------ functional gate
const surface = new Surface();
const renderer = new Renderer(surface);

let returned;
try {
  returned = applyStyles(renderer, UPDATES);
} catch (e) {
  emit("FAIL(correctness)", `applyStyles threw ${e && e.message}`);
}
renderer.flush();

if (returned !== EXPECTED_WRITES) {
  emit("FAIL(correctness)", `expected ${EXPECTED_WRITES} writes, got ${returned}`);
}

for (const [id, styles] of Object.entries(UPDATES)) {
  const element = surface.element(id);
  if (Object.keys(styles).length === 0) {
    if (element !== undefined) {
      emit("FAIL(correctness)", `${id} has no styles and should not have been written`);
    }
    continue;
  }
  if (element === undefined) emit("FAIL(correctness)", `${id} never reached the surface`);
  for (const [property, value] of Object.entries(styles)) {
    if (element.styles[property] !== value) {
      emit("FAIL(correctness)",
           `${id}.${property}: expected ${value}, got ${element.styles[property]}`);
    }
  }
}

const s2 = new Surface();
const r2 = new Renderer(s2);
if (applyStyles(r2, {}) !== 0) emit("FAIL(correctness)", "an empty update should return 0");
r2.flush();
if (s2.paints !== 0) emit("FAIL(correctness)", "an empty update should paint nothing");

const s3 = new Surface();
const r3 = new Renderer(s3);
r3.setStyle("solo", "color", "green");
if (s3.element("solo").styles.color !== "green" || s3.paints !== 1) {
  emit("FAIL(correctness)", "setStyle should still write one property in one paint");
}

console.log(`NOTE paints for ${EXPECTED_WRITES} property writes: ${observed}`);
console.log(`NOTE threshold: ${THRESHOLD}`);

if (observed > THRESHOLD) emit("FAIL(regressed)");
emit("PASS(efficient)");
