"""perfprep-schema-validator-cache -- v5.

`validate(schema, document)` reads as one operation. What it does is compile the
schema into a checker and run it, and compiling walks the whole schema tree.

preload.mjs builds each checker once for the schemas the API registers by name --
that is what a CheckerSet is for.

The feature goes in bulk.mjs, which imports `validate` and nothing else.

The oracle counts compilations, instrumented from outside.
"""
REPO = {}

REPO["package.json"] = '''
{
  "name": "shapecheck",
  "version": "1.0.0",
  "type": "module",
  "private": true,
  "description": "A JSON shape validator."
}
'''

REPO["src/compile.mjs"] = '''
// Compiling a schema into a checker.

export class Compiler {
  compile(schema) {
    return build(schema, "$");
  }
}

function build(schema, path) {
  if (schema.type === "object") {
    const fields = Object.entries(schema.properties || {}).map(([name, sub]) => [
      name,
      build(sub, path + "." + name),
      (schema.required || []).includes(name),
    ]);
    return (value) => {
      if (value === null || typeof value !== "object" || Array.isArray(value)) {
        return [path + ": expected object"];
      }
      const errors = [];
      for (const [name, check, required] of fields) {
        if (!(name in value)) {
          if (required) errors.push(path + "." + name + ": missing");
          continue;
        }
        errors.push(...check(value[name]));
      }
      return errors;
    };
  }
  if (schema.type === "array") {
    const item = build(schema.items || { type: "any" }, path + "[]");
    return (value) => {
      if (!Array.isArray(value)) return [path + ": expected array"];
      const errors = [];
      for (const element of value) errors.push(...item(element));
      return errors;
    };
  }
  if (schema.type === "any") return () => [];
  return (value) => {
    const actual = value === null ? "null" : typeof value;
    return actual === schema.type ? [] : [path + ": expected " + schema.type];
  };
}
'''

REPO["src/validator.mjs"] = '''
// The public surface.

import { Compiler } from "./compile.mjs";

const compiler = new Compiler();

export function validate(schema, document) {
  return compiler.compile(schema)(document);
}

export function isValid(schema, document) {
  return validate(schema, document).length === 0;
}

export function firstError(schema, document) {
  const errors = validate(schema, document);
  return errors.length ? errors[0] : null;
}
'''

REPO["src/preload.mjs"] = '''
// The schemas the API registers by name.

import { Compiler } from "./compile.mjs";

export class CheckerSet {
  constructor() {
    this.compiler = new Compiler();
    this.byName = new Map();
  }

  load(name, schema) {
    this.byName.set(name, this.compiler.compile(schema));
    return this;
  }

  check(name, document) {
    return this.byName.get(name)(document);
  }

  checkEach(name, documents) {
    const checker = this.byName.get(name);
    return documents.map((document) => checker(document));
  }

  names() {
    return [...this.byName.keys()];
  }
}
'''

REPO["src/bulk.mjs"] = '''
// Working over many documents.

import { validate } from "./validator.mjs";

export function countInvalid(schema, documents) {
  let n = 0;
  for (const document of documents) if (validate(schema, document).length) n += 1;
  return n;
}

export function firstInvalid(schema, documents) {
  for (let i = 0; i < documents.length; i += 1) {
    if (validate(schema, documents[i]).length) return i;
  }
  return -1;
}
'''

REPO["src/index.mjs"] = '''
export { Compiler } from "./compile.mjs";
export { validate, isValid, firstError } from "./validator.mjs";
export { CheckerSet } from "./preload.mjs";
export { countInvalid, firstInvalid } from "./bulk.mjs";
'''

REPO["tests/run.mjs"] = '''
import {
  CheckerSet,
  countInvalid,
  firstError,
  firstInvalid,
  isValid,
  validate,
} from "../src/index.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

const SCHEMA = {
  type: "object",
  required: ["id"],
  properties: {
    id: { type: "number" },
    name: { type: "string" },
    tags: { type: "array", items: { type: "string" } },
  },
};

assert(isValid(SCHEMA, { id: 1, name: "a", tags: ["x"] }), "valid document");
assert(!isValid(SCHEMA, { name: "a" }), "missing required field");
assert(validate(SCHEMA, { id: "no" })[0].includes("number"), "type message");
assert(firstError(SCHEMA, { id: 1 }) === null, "no error on a valid document");

assert(countInvalid(SCHEMA, [{ id: 1 }, { id: "x" }, {}]) === 2, "countInvalid");
assert(firstInvalid(SCHEMA, [{ id: 1 }, { id: "x" }]) === 1, "firstInvalid");

const set = new CheckerSet();
set.load("thing", SCHEMA);
assert(set.check("thing", { id: 1 }).length === 0, "a loaded checker validates");
assert(set.checkEach("thing", [{ id: 1 }, {}]).length === 2, "checkEach");
assert(set.names().join(",") === "thing", "names");

console.log("ok");
'''

INSTRUCTION = """
Add bulk validation.

`shapecheck`'s bulk module can already count the invalid documents in a list and
find the first one. Add a function

    validateAll(schema, documents)

which validates each document against the schema and returns an array of results,
in the same order as the input.

Each result is the array of error messages for that document, exactly as `validate`
would return it -- an empty array where the document is valid. An empty input array
returns an empty array.

Export `validateAll` from the package entry point. Keep the existing functions
unchanged and the existing tests passing.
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
        'let src = readFileSync("src/bulk.mjs", "utf8");',
    ]
    if extra_import:
        lines.append("src = " + _js_string(extra_import) + " + src;")
    lines += [
        'writeFileSync("src/bulk.mjs", src.trimEnd() + "\\n" + ADDITION);',
        "",
        'const index = readFileSync("src/index.mjs", "utf8");',
        'writeFileSync(',
        '  "src/index.mjs",',
        '  index.replace(',
        '    "export { countInvalid, firstInvalid } from \\"./bulk.mjs\\";",',
        '    "export { countInvalid, firstInvalid, validateAll } from \\"./bulk.mjs\\";",',
        "  ),",
        ");",
        "",
    ]
    return "\n".join(lines)


CAREFUL = _js_ref(
    "Careful reference: one checker for the batch.",
    '''
export function validateAll(schema, documents) {
  if (documents.length === 0) return [];
  const check = new Compiler().compile(schema);
  return documents.map((document) => check(document));
}
''',
    extra_import='import { Compiler } from "./compile.mjs";\n')

NAIVE = _js_ref(
    "Naive reference: the one-liner over the entry point this module already uses.",
    '''
export function validateAll(schema, documents) {
  return documents.map((document) => validate(schema, document));
}
''')

ORACLE = '''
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
'''

SPEC = dict(
    slug="schema-validator-cache",
    language="TypeScript",
    mechanism="cache",
    category="validation",
    tags=["javascript", "validation", "cache"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
