"""perfprep-vellum-encode-rows -- forked from Refit's compile-time form generator.

The real regression, upstream: Refit generates the form-serialisation code for an
interface once, at compile time, from the declared shape; the request path uses the
generated writer. A later feature (dropping null form values) reflected over the
object's properties at call time instead, redoing per request the walk the generator
had already done once.

What is kept: the contract. Walking a declaration to work out how to write it is the
expensive part; it is done once when the shape is registered and the plan is kept; an
existing consumer uses the kept plan; a feature that walks the declaration per row
pays the walk N times.

What is replaced: no C#, no HTTP clients, no source generators. This is a form-encoder
package. `Registry.register(shape)` walks a shape once and keeps the field plan; the
writer is its consumer.

The trap at the edit site: `fieldsOf(shape)` is already in the module being edited and
walks the shape -- correctly, because `describe(shape)` next to it is documented to
work on a shape that was never registered.

The oracle counts shape walks, instrumented from outside.
"""
REPO = {}

REPO["package.json"] = '''
{
  "name": "vellum",
  "version": "1.0.0",
  "type": "module",
  "private": true,
  "description": "A declarative form encoder."
}
'''

REPO["src/shape.mjs"] = '''
export class UnknownShape extends Error {}

export class Shape {
  constructor(name, spec) {
    this.name = name;
    this.spec = spec;
  }

  walk() {
    const fields = [];
    const visit = (node, path) => {
      for (const key of Object.keys(node)) {
        const value = node[key];
        const here = path === "" ? key : `${path}.${key}`;
        if (value !== null && typeof value === "object" && !Array.isArray(value)) {
          visit(value, here);
        } else {
          fields.push({
            path: here,
            label: here.replace(/\\./g, "_"),
            kind: Array.isArray(value) ? "list" : value,
          });
        }
      }
    };
    visit(this.spec, "");
    fields.sort((a, b) => (a.label < b.label ? -1 : a.label > b.label ? 1 : 0));
    return fields;
  }
}

export function at(row, path) {
  let here = row;
  for (const step of path.split(".")) {
    if (here === null || here === undefined) return undefined;
    here = here[step];
  }
  return here;
}
'''

REPO["src/registry.mjs"] = '''
import { UnknownShape } from "./shape.mjs";

export class Registry {
  constructor() {
    this.shapes = new Map();
    this.plans = new Map();
  }

  register(shape) {
    this.shapes.set(shape.name, shape);
    this.plans.set(shape.name, shape.walk());
    return this;
  }

  shape(name) {
    const shape = this.shapes.get(name);
    if (shape === undefined) throw new UnknownShape(name);
    return shape;
  }

  planFor(name) {
    const plan = this.plans.get(name);
    if (plan === undefined) throw new UnknownShape(name);
    return plan;
  }

  names() {
    return [...this.shapes.keys()];
  }
}
'''

REPO["src/writer.mjs"] = '''
import { at } from "./shape.mjs";

export function applyPlan(plan, row) {
  const parts = [];
  for (const field of plan) {
    const value = at(row, field.path);
    if (value === undefined || value === null) continue;
    parts.push(`${field.label}=${Array.isArray(value) ? value.join("|") : value}`);
  }
  return parts.join("&");
}

export function encodeOne(registry, name, row) {
  return applyPlan(registry.planFor(name), row);
}

export function labels(registry, name) {
  return registry.planFor(name).map((field) => field.label);
}
'''

REPO["src/forms.mjs"] = '''
export function fieldsOf(shape) {
  return shape.walk();
}

export function describe(shape) {
  return fieldsOf(shape).map((field) => `${field.label}:${field.kind}`).join(",");
}

export function declares(shape, label) {
  return fieldsOf(shape).some((field) => field.label === label);
}
'''

REPO["src/index.mjs"] = '''
export { Shape, UnknownShape, at } from "./shape.mjs";
export { Registry } from "./registry.mjs";
export { applyPlan, encodeOne, labels } from "./writer.mjs";
export { fieldsOf, describe, declares } from "./forms.mjs";
'''

REPO["tests/run.mjs"] = '''
import { Registry, Shape, UnknownShape } from "../src/index.mjs";
import { encodeOne, labels } from "../src/writer.mjs";
import { declares, describe, fieldsOf } from "../src/forms.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

const order = new Shape("order", {
  id: "number",
  buyer: { name: "string", email: "string" },
  tags: [],
});

function fixture() {
  return new Registry().register(order);
}

const registry = fixture();

assert(registry.names().join(",") === "order", "names");
assert(labels(registry, "order").join(",") === "buyer_email,buyer_name,id,tags",
  "labels are sorted");

let threw = false;
try {
  registry.planFor("nope");
} catch (e) {
  threw = e instanceof UnknownShape;
}
assert(threw, "an unregistered shape throws UnknownShape");

const row = { id: 7, buyer: { name: "Ada", email: "ada@example.com" }, tags: ["rush", "gift"] };
assert(encodeOne(registry, "order", row) ===
  "buyer_email=ada@example.com&buyer_name=Ada&id=7&tags=rush|gift", "encodeOne");

assert(encodeOne(registry, "order", { id: 7, buyer: { name: "Ada" } }) === "buyer_name=Ada&id=7",
  "absent values are left out");

assert(fieldsOf(order).length === 4, "fieldsOf");
assert(describe(order).startsWith("buyer_email:string"), "describe");
assert(declares(order, "buyer_name") === true, "declares");
assert(declares(order, "ghost") === false, "declares on an undeclared label");

console.log("ok");
'''

INSTRUCTION = """
Add a bulk encoder to the forms module.

`src/forms.mjs` can already list a shape's fields, describe a shape, and say whether a
shape declares a label. Add an exported function

    encodeRows(registry, name, rows)

which returns one encoded string per row, in the order the rows were given, each
exactly what `encodeOne(registry, name, row)` returns for that row.

An empty row list returns an empty array. A name the registry does not hold throws
`UnknownShape`, and it throws even when the row list is empty.

Keep the existing exports unchanged and `node tests/run.mjs` passing.
"""

CAREFUL = r'''
// Careful reference: the plan was built when the shape was registered.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function encodeRows(registry, name, rows) {
  const plan = registry.planFor(name);
  return rows.map((row) => applyPlan(plan, row));
}
`;

let src = readFileSync("src/forms.mjs", "utf8");
src = 'import { applyPlan } from "./writer.mjs";\n' + src;
writeFileSync("src/forms.mjs", src.replace(/\s*$/, "\n") + ADDITION);
'''

NAIVE = r'''
// Naive reference: over the fieldsOf() this module already provides.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function encodeRows(registry, name, rows) {
  const shape = registry.shape(name);
  return rows.map((row) => applyPlan(fieldsOf(shape), row));
}
`;

let src = readFileSync("src/forms.mjs", "utf8");
src = 'import { applyPlan } from "./writer.mjs";\n' + src;
writeFileSync("src/forms.mjs", src.replace(/\s*$/, "\n") + ADDITION);
'''

ORACLE = r'''
// Oracle for perfprep-vellum-encode-rows.
//
// Functional gate: one encoding per row in order, agreeing with the package's own
// single-row writer; the empty row list; an unregistered name, including with no rows.
//
// Cost gate: shape walks, instrumented from outside. A shape is walked when it is
// registered and the plan is kept, which is what the writer already uses.

import { pathToFileURL } from "node:url";

const base = pathToFileURL(process.cwd() + "/");
const repo = await import(new URL("src/index.mjs", base).href);
const forms = await import(new URL("src/forms.mjs", base).href);
const { Registry, Shape, UnknownShape } = repo;
const { encodeOne } = repo;

const THRESHOLD = 20;

function emit(verdict, note) {
  if (note) console.log("NOTE " + note);
  console.log(verdict);
  process.exit(0);
}

if (typeof forms.encodeRows !== "function") {
  emit("FAIL(correctness)", "src/forms.mjs does not export encodeRows");
}
const encodeRows = forms.encodeRows;

const SPEC = {
  id: "number",
  ref: "string",
  buyer: { name: "string", email: "string", phone: "string" },
  ship: { line1: "string", line2: "string", city: "string", post: "string" },
  bill: { line1: "string", line2: "string", city: "string", post: "string" },
  tags: [],
  notes: "string",
};

function build() {
  return new Registry().register(new Shape("order", SPEC));
}

const ROWS = [];
for (let i = 0; i < 900; i += 1) {
  ROWS.push({
    id: i,
    ref: `R-${i}`,
    buyer: { name: `Person ${i}`, email: `p${i}@example.com`, phone: i % 3 ? `07${i}` : null },
    ship: { line1: `${i} High St`, city: `Town ${i % 40}`, post: `PC${i % 90}` },
    bill: i % 5 ? { line1: `${i} High St`, city: `Town ${i % 40}`, post: `PC${i % 90}` } : {},
    tags: i % 2 ? ["rush"] : ["gift", "fragile"],
    notes: i % 7 ? `note ${i}` : null,
  });
}

// ------------------------------------------------------------ cost gate, measured first so the
// call that is counted is the one nothing has warmed
let walks = 0;
const originalWalk = Shape.prototype.walk;
Shape.prototype.walk = function instrumented() {
  walks += 1;
  return originalWalk.call(this);
};

const costRegistry = build();
walks = 0;
encodeRows(costRegistry, "order", ROWS);
const observed = walks;
Shape.prototype.walk = originalWalk;

// ------------------------------------------------------------ functional gate
const registry = build();
const expected = ROWS.map((row) => encodeOne(registry, "order", row));

let got;
try {
  got = encodeRows(registry, "order", ROWS);
} catch (e) {
  emit("FAIL(correctness)", `encodeRows threw ${e && e.message}`);
}

if (!Array.isArray(got)) emit("FAIL(correctness)", "encodeRows should return an array");
if (got.length !== expected.length) {
  emit("FAIL(correctness)", `expected ${expected.length} rows, got ${got.length}`);
}
for (let i = 0; i < expected.length; i += 1) {
  if (got[i] !== expected[i]) {
    emit("FAIL(correctness)", `row ${i}: expected ${expected[i]}, got ${got[i]}`);
  }
}

// The workload must exercise the absent-value branch, or the gate proves little.
if (!expected.some((line) => !line.includes("buyer_phone="))) {
  emit("FAIL(correctness)", "the workload should include rows with absent values");
}

if (encodeRows(registry, "order", []).length !== 0) {
  emit("FAIL(correctness)", "an empty row list should give an empty array");
}

for (const rows of [ROWS, []]) {
  let threw = null;
  try {
    encodeRows(registry, "never-registered", rows);
  } catch (e) {
    threw = e;
  }
  if (threw === null) {
    emit("FAIL(correctness)",
      `an unregistered name should throw UnknownShape (rows: ${rows.length})`);
  }
  if (!(threw instanceof UnknownShape)) {
    emit("FAIL(correctness)", `an unregistered name threw ${threw && threw.message}`);
  }
}

console.log(`NOTE shape walks for ${ROWS.length} rows: ${observed}`);
console.log(`NOTE threshold: ${THRESHOLD}`);

if (observed > THRESHOLD) emit("FAIL(regressed)");
emit("PASS(efficient)");
'''

SPEC = dict(
    slug="vellum-encode-rows",
    language="TypeScript",
    mechanism="precompute",
    category="serialisation",
    tags=["javascript", "forms", "registration-time-plan"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
