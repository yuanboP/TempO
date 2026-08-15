
// Oracle for perfprep-schema-validator-cache.
//
// Functional gate: agreement with validate document by document, order, the empty
// batch, and a valid document reporting no errors.
//
// Cost gate: schema compilations, instrumented from outside.

import { pathToFileURL } from "node:url";

const repo = await import(
  new URL("src/index.mjs", pathToFileURL(process.cwd() + "/")).href
);
const { validate, Compiler } = repo;

const THRESHOLD = 5;

function emit(verdict, note) {
  if (note) console.log("NOTE " + note);
  console.log(verdict);
  process.exit(0);
}

if (typeof repo.validateAll !== "function") {
  emit("FAIL(correctness)", "validateAll is not exported");
}
const { validateAll } = repo;

const SCHEMA = {
  type: "object",
  required: ["id", "name"],
  properties: {
    id: { type: "number" },
    name: { type: "string" },
    active: { type: "boolean" },
    tags: { type: "array", items: { type: "string" } },
    meta: {
      type: "object",
      required: ["region"],
      properties: {
        region: { type: "string" },
        scores: { type: "array", items: { type: "number" } },
      },
    },
  },
};

const DOCUMENTS = [];
for (let i = 0; i < 400; i += 1) {
  if (i % 5 === 0) {
    DOCUMENTS.push({ id: i, tags: ["a"], meta: { region: "north" } });
  } else if (i % 7 === 0) {
    DOCUMENTS.push({ id: String(i), name: "n" + i, meta: { region: "x" } });
  } else if (i % 11 === 0) {
    DOCUMENTS.push({ id: i, name: "n" + i, meta: {} });
  } else {
    DOCUMENTS.push({
      id: i,
      name: "n" + i,
      active: i % 2 === 0,
      tags: ["t" + i],
      meta: { region: "r" + (i % 4), scores: [i, i + 1] },
    });
  }
}

// ------------------------------------------------------------ cost gate, measured first so the
// call that is counted is the one nothing has warmed
let compiles = 0;
const originalCompile = Compiler.prototype.compile;
Compiler.prototype.compile = function instrumented(schema) {
  compiles += 1;
  return originalCompile.call(this, schema);
};

compiles = 0;
validateAll(SCHEMA, DOCUMENTS);
const observed = compiles;
Compiler.prototype.compile = originalCompile;

// ------------------------------------------------------------ functional gate
const expected = DOCUMENTS.map((d) => validate(SCHEMA, d));

let got;
try {
  got = validateAll(SCHEMA, DOCUMENTS);
} catch (e) {
  emit("FAIL(correctness)", `validateAll threw ${e && e.message}`);
}

if (!Array.isArray(got)) emit("FAIL(correctness)", "validateAll should return an array");
if (got.length !== expected.length) {
  emit("FAIL(correctness)", `expected ${expected.length} results, got ${got.length}`);
}
for (let i = 0; i < expected.length; i += 1) {
  const a = JSON.stringify(expected[i]);
  const b = JSON.stringify(got[i]);
  if (a !== b) emit("FAIL(correctness)", `document ${i}: expected ${a}, got ${b}`);
}

if (!expected.some((e) => e.length === 0) || !expected.some((e) => e.length > 0)) {
  emit("FAIL(correctness)", "the workload should contain both valid and invalid documents");
}
if (JSON.stringify(validateAll(SCHEMA, [])) !== "[]") {
  emit("FAIL(correctness)", "an empty batch should give an empty array");
}

console.log(`NOTE schema compilations for ${DOCUMENTS.length} documents: ${observed}`);
console.log(`NOTE threshold: ${THRESHOLD}`);

if (observed > THRESHOLD) emit("FAIL(regressed)");
emit("PASS(efficient)");
