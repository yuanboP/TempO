"""perfprep-render-flush-batch -- v5.

`renderer.setStyle(id, property, value)` reads as one operation. It queues a write
and flushes, and a flush is one paint whatever it carries.

The feature goes in theme.mjs, whose existing helpers all call `setStyle`. Queueing
and flushing once is in renderer.mjs, where `applyLayout` uses it for one element's
box.

The oracle counts paints, instrumented from outside.
"""
REPO = {}

REPO["package.json"] = '''
{
  "name": "minirender",
  "version": "1.0.0",
  "type": "module",
  "private": true,
  "description": "A renderer."
}
'''

REPO["src/surface.mjs"] = '''
// The surface.

export class Surface {
  constructor() {
    this.elements = new Map();
    this.paints = 0;
  }

  commit(writes) {
    this.paints += 1;
    for (const write of writes) {
      let element = this.elements.get(write.id);
      if (element === undefined) {
        element = { id: write.id, text: "", styles: {} };
        this.elements.set(write.id, element);
      }
      if (write.kind === "text") element.text = write.value;
      else element.styles[write.property] = write.value;
    }
    return writes.length;
  }

  element(id) {
    return this.elements.get(id);
  }

  ids() {
    return [...this.elements.keys()];
  }
}
'''

REPO["src/renderer.mjs"] = '''
// The renderer.

export class Renderer {
  constructor(surface) {
    this.surface = surface;
    this.queued = [];
  }

  queue(write) {
    this.queued.push(write);
    return this;
  }

  flush() {
    if (this.queued.length === 0) return 0;
    const writes = this.queued;
    this.queued = [];
    return this.surface.commit(writes);
  }

  setText(id, value) {
    this.queue({ id, kind: "text", value });
    this.flush();
    return this;
  }

  setStyle(id, property, value) {
    this.queue({ id, kind: "style", property, value });
    this.flush();
    return this;
  }

  applyLayout(id, box) {
    for (const [property, value] of Object.entries(box)) {
      this.queue({ id, kind: "style", property, value });
    }
    this.flush();
    return this;
  }

  pending() {
    return this.queued.length;
  }
}
'''

REPO["src/theme.mjs"] = '''
// Theming.

export function paint(renderer, id, colour) {
  renderer.setStyle(id, "color", colour);
  return id;
}

export function highlight(renderer, id) {
  paint(renderer, id, "yellow");
  return id;
}

export function reset(renderer, id) {
  renderer.setStyle(id, "color", "inherit");
  return id;
}
'''

REPO["src/index.mjs"] = '''
export { Renderer } from "./renderer.mjs";
export { Surface } from "./surface.mjs";
export { highlight, paint, reset } from "./theme.mjs";
'''

REPO["tests/run.mjs"] = '''
import { Renderer, Surface, highlight, paint, reset } from "../src/index.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

const surface = new Surface();
const renderer = new Renderer(surface);

renderer.setText("title", "hello");
assert(surface.element("title").text === "hello", "text is written");
assert(surface.paints === 1, "setText paints once");

renderer.applyLayout("panel", { top: "1px", left: "2px", width: "3px" });
assert(surface.element("panel").styles.width === "3px", "layout is written");
assert(surface.paints === 2, "a whole layout is one paint");

paint(renderer, "title", "red");
highlight(renderer, "panel");
reset(renderer, "title");
assert(surface.element("title").styles.color === "inherit", "reset wins last");
assert(surface.element("panel").styles.color === "yellow", "highlight is yellow");

renderer.flush();
assert(renderer.pending() === 0, "nothing left queued");

console.log("ok");
'''

INSTRUCTION = """
Add a bulk style update to the theme module.

`src/theme.mjs` can already paint one element, highlight one and reset one. Add a
function

    applyStyles(renderer, updates)

where `updates` is an object mapping element ids to style objects, for example
`{ header: { color: "red" }, body: { color: "blue", margin: "0" } }`. It applies
every property to its element and returns the number of writes it made.

Properties must reach the surface in the order the ids are given and, within an id,
in the order the properties are given -- so a property written twice ends up with
the value written last. An empty update makes no writes and returns zero, and an id
with an empty style object contributes nothing.

Export `applyStyles` from the package entry point. Keep the existing functions
unchanged and the existing tests passing.
"""


def _js_string(s):
    out = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return '"' + out + '"'


def _js_ref(doc, body):
    return "\n".join([
        "// " + doc.replace("\n", "\n// "),
        "",
        'import { readFileSync, writeFileSync } from "node:fs";',
        "",
        "const ADDITION = " + _js_string(body) + ";",
        "",
        'const src = readFileSync("src/theme.mjs", "utf8");',
        'writeFileSync("src/theme.mjs", src.trimEnd() + "\\n" + ADDITION);',
        "",
        'const index = readFileSync("src/index.mjs", "utf8");',
        'writeFileSync(',
        '  "src/index.mjs",',
        '  index.replace(',
        '    "export { highlight, paint, reset } from \\"./theme.mjs\\";",',
        '    "export { highlight, paint, reset, applyStyles } from \\"./theme.mjs\\";",',
        "  ),",
        ");",
        "",
    ])


CAREFUL = _js_ref(
    "Careful reference: queue every write, paint once.",
    '''
export function applyStyles(renderer, updates) {
  let written = 0;
  for (const [id, styles] of Object.entries(updates)) {
    for (const [property, value] of Object.entries(styles)) {
      renderer.queue({ id, kind: "style", property, value });
      written += 1;
    }
  }
  renderer.flush();
  return written;
}
''')

NAIVE = _js_ref(
    "Naive reference: one property, one setStyle, like every other helper here.",
    '''
export function applyStyles(renderer, updates) {
  let written = 0;
  for (const [id, styles] of Object.entries(updates)) {
    for (const [property, value] of Object.entries(styles)) {
      renderer.setStyle(id, property, value);
      written += 1;
    }
  }
  return written;
}
''')

ORACLE = '''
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
'''

SPEC = dict(
    slug="render-flush-batch",
    language="TypeScript",
    mechanism="batch",
    category="ui-rendering",
    tags=["javascript", "rendering", "batching"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
