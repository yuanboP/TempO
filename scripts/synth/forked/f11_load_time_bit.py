"""perfprep-quire-clear-plan -- forked from Starlette's initial_session_was_empty bit.

The real regression, upstream: Starlette's session middleware records one bit when the
request comes in -- whether the incoming session was empty -- because answering that
later would mean going back to the raw cookie. The response path reads the bit to
decide whether a clear-cookie header is needed. A later feature recomputed the same
answer from the stored form instead of reading the bit that was already taken.

What is kept: the contract. A fact about the stored form is expensive to recover, is
captured once at load time and kept, an existing consumer reads the captured value,
and a feature that recovers it from storage pays the expensive recovery per item.

What is replaced: no HTTP, no cookies, no sessions. This is a form-draft package. A
`Store` loads drafts from stored text; recovering the stored fields means parsing that
text, so `load` records `loadedBlank` while it is already parsing. The persist path is
the consumer.

The trap at the edit site: `wasBlank(draft)` is already in the module being edited and
reparses the stored text -- correctly, because `diff(draft)` next to it needs the
stored fields themselves, not just the bit.

The oracle counts stored-text parses, instrumented from outside.
"""
REPO = {}

REPO["package.json"] = '''
{
  "name": "quire",
  "version": "1.0.0",
  "type": "module",
  "private": true,
  "description": "A form-draft store."
}
'''

REPO["src/draft.mjs"] = '''
export class UnknownDraft extends Error {}

export class Draft {
  constructor(id, stored, fields, loadedBlank) {
    this.id = id;
    this.stored = stored;
    this.fields = fields;
    this.loadedBlank = loadedBlank;
  }

  storedFields() {
    const out = {};
    for (const chunk of this.stored.split("&")) {
      if (chunk === "") continue;
      const cut = chunk.indexOf("=");
      const key = cut < 0 ? chunk : chunk.slice(0, cut);
      const raw = cut < 0 ? "" : chunk.slice(cut + 1);
      let value = "";
      for (let i = 0; i < raw.length; i += 1) {
        const ch = raw[i];
        if (ch === "+") value += " ";
        else if (ch === "%") {
          value += String.fromCharCode(parseInt(raw.slice(i + 1, i + 3), 16));
          i += 2;
        } else value += ch;
      }
      out[key] = value;
    }
    return out;
  }

  set(key, value) {
    this.fields[key] = value;
    return this;
  }

  clear() {
    this.fields = {};
    return this;
  }

  blank() {
    return Object.keys(this.fields).length === 0;
  }
}
'''

REPO["src/store.mjs"] = '''
import { Draft, UnknownDraft } from "./draft.mjs";

export class Store {
  constructor() {
    this.drafts = new Map();
  }

  load(id, stored) {
    const draft = new Draft(id, stored, {}, true);
    const fields = draft.storedFields();
    draft.fields = fields;
    draft.loadedBlank = Object.keys(fields).length === 0;
    this.drafts.set(id, draft);
    return draft;
  }

  get(id) {
    const draft = this.drafts.get(id);
    if (draft === undefined) throw new UnknownDraft(id);
    return draft;
  }

  has(id) {
    return this.drafts.has(id);
  }

  ids() {
    return [...this.drafts.keys()];
  }

  size() {
    return this.drafts.size;
  }
}
'''

REPO["src/persist.mjs"] = '''
export function shouldPersist(draft) {
  if (draft.blank()) return !draft.loadedBlank;
  return true;
}

export function persistPlan(store) {
  return store.ids().filter((id) => shouldPersist(store.get(id)));
}

export function untouched(store) {
  return store.ids().filter((id) => {
    const draft = store.get(id);
    return draft.loadedBlank && draft.blank();
  });
}
'''

REPO["src/plan.mjs"] = '''
export function wasBlank(draft) {
  return Object.keys(draft.storedFields()).length === 0;
}

export function diff(draft) {
  const before = draft.storedFields();
  const out = { added: [], removed: [], changed: [] };
  for (const key of Object.keys(draft.fields)) {
    if (!(key in before)) out.added.push(key);
    else if (before[key] !== draft.fields[key]) out.changed.push(key);
  }
  for (const key of Object.keys(before)) {
    if (!(key in draft.fields)) out.removed.push(key);
  }
  return out;
}

export function touched(draft) {
  const d = diff(draft);
  return d.added.length + d.removed.length + d.changed.length > 0;
}
'''

REPO["src/index.mjs"] = '''
export { Draft, UnknownDraft } from "./draft.mjs";
export { Store } from "./store.mjs";
export { shouldPersist, persistPlan, untouched } from "./persist.mjs";
export { wasBlank, diff, touched } from "./plan.mjs";
'''

REPO["tests/run.mjs"] = '''
import { Store, UnknownDraft } from "../src/index.mjs";
import { persistPlan, shouldPersist, untouched } from "../src/persist.mjs";
import { diff, touched, wasBlank } from "../src/plan.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

function fixture() {
  const store = new Store();
  store.load("a", "name=Ada&city=Bath");
  store.load("b", "");
  store.load("c", "note=hello+world");
  return store;
}

const store = fixture();

assert(store.size() === 3, "size");
assert(store.ids().join(",") === "a,b,c", "ids in load order");
assert(store.get("a").fields.name === "Ada", "load parses stored text");
assert(store.get("c").fields.note === "hello world", "load decodes + as space");
assert(store.get("b").loadedBlank === true, "a blank stored draft loads blank");
assert(store.get("a").loadedBlank === false, "a filled stored draft does not");

let threw = false;
try {
  store.get("nope");
} catch (e) {
  threw = e instanceof UnknownDraft;
}
assert(threw, "an unknown id throws UnknownDraft");

assert(wasBlank(store.get("b")) === true, "wasBlank");
assert(wasBlank(store.get("a")) === false, "wasBlank on a filled draft");
assert(touched(store.get("a")) === false, "a freshly loaded draft is untouched");
store.get("a").set("city", "Bristol");
assert(diff(store.get("a")).changed.join(",") === "city", "diff sees a change");

assert(shouldPersist(store.get("b")) === false, "a draft blank all along need not persist");
store.get("c").clear();
assert(shouldPersist(store.get("c")) === true, "a draft emptied since load must persist");
assert(persistPlan(store).join(",") === "a,c", "persistPlan");
assert(untouched(store).join(",") === "b", "untouched");

console.log("ok");
'''

INSTRUCTION = """
Add a clear plan to the plan module.

`src/plan.mjs` can already say whether a draft's stored copy was blank, diff a draft
against its stored copy, and say whether a draft was touched. Add an exported function

    clearPlan(store)

which returns the ids of the drafts whose stored copy needs clearing: those that are
blank now but were not blank when they were loaded.

The ids come back in the order the drafts were loaded. A store holding nothing gives
an empty array.

Keep the existing exports unchanged and `node tests/run.mjs` passing.
"""

CAREFUL = r'''
// Careful reference: the bit was taken at load, the way the persist path reads it.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function clearPlan(store) {
  const out = [];
  for (const id of store.ids()) {
    const draft = store.get(id);
    if (!draft.loadedBlank && draft.blank()) out.push(id);
  }
  return out;
}
`;

const src = readFileSync("src/plan.mjs", "utf8");
writeFileSync("src/plan.mjs", src.replace(/\s*$/, "\n") + ADDITION);
'''

NAIVE = r'''
// Naive reference: over the wasBlank() this module already provides.

import { readFileSync, writeFileSync } from "node:fs";

const ADDITION = `
export function clearPlan(store) {
  return store.ids().filter((id) => {
    const draft = store.get(id);
    return !wasBlank(draft) && draft.blank();
  });
}
`;

const src = readFileSync("src/plan.mjs", "utf8");
writeFileSync("src/plan.mjs", src.replace(/\s*$/, "\n") + ADDITION);
'''

ORACLE = r'''
// Oracle for perfprep-quire-clear-plan.
//
// Functional gate: exactly the drafts blank now but not blank at load, in load order;
// the empty store.
//
// Cost gate: stored-text parses, instrumented from outside. Whether a draft's stored
// copy was blank is recorded while `load` is already parsing, which is what the
// persist path already reads.

import { pathToFileURL } from "node:url";

const base = pathToFileURL(process.cwd() + "/");
const repo = await import(new URL("src/index.mjs", base).href);
const plan = await import(new URL("src/plan.mjs", base).href);
const { Draft, Store } = repo;

const THRESHOLD = 40;

function emit(verdict, note) {
  if (note) console.log("NOTE " + note);
  console.log(verdict);
  process.exit(0);
}

if (typeof plan.clearPlan !== "function") {
  emit("FAIL(correctness)", "src/plan.mjs does not export clearPlan");
}
const clearPlan = plan.clearPlan;

// Four shapes, so every combination of (blank at load, blank now) is present:
//   0 -> filled at load, emptied since   -> must be listed
//   1 -> filled at load, still filled    -> must not
//   2 -> blank at load, still blank      -> must not
//   3 -> blank at load, filled since     -> must not
function build() {
  const store = new Store();
  for (let i = 0; i < 800; i += 1) {
    const shape = i % 4;
    const stored =
      shape === 2 || shape === 3
        ? ""
        : `name=Person+${i}&city=Town+${i % 30}&note=${"x".repeat(20 + (i % 40))}`;
    const draft = store.load(`d${i}`, stored);
    if (shape === 0) draft.clear();
    if (shape === 3) draft.set("note", "written since load");
  }
  return store;
}

// ------------------------------------------------------------ cost gate, measured first so the
// call that is counted is the one nothing has warmed
let parses = 0;
const originalStoredFields = Draft.prototype.storedFields;
Draft.prototype.storedFields = function instrumented() {
  parses += 1;
  return originalStoredFields.call(this);
};

const costStore = build();
parses = 0;
clearPlan(costStore);
const observed = parses;
Draft.prototype.storedFields = originalStoredFields;

// ------------------------------------------------------------ functional gate
const store = build();

const expected = store.ids().filter((id) => {
  const draft = store.get(id);
  return !draft.loadedBlank && draft.blank();
});

let got;
try {
  got = clearPlan(store);
} catch (e) {
  emit("FAIL(correctness)", `clearPlan threw ${e && e.message}`);
}

if (!Array.isArray(got)) emit("FAIL(correctness)", "clearPlan should return an array");
if (got.length !== expected.length) {
  emit("FAIL(correctness)", `expected ${expected.length} ids, got ${got.length}`);
}
for (let i = 0; i < expected.length; i += 1) {
  if (got[i] !== expected[i]) {
    emit("FAIL(correctness)", `position ${i}: expected ${expected[i]}, got ${got[i]}`);
  }
}

// The four shapes must all be represented, or the gate above proves nothing.
if (expected.length !== 200) {
  emit("FAIL(correctness)", `the workload should list 200 drafts, listed ${expected.length}`);
}

if (clearPlan(new Store()).length !== 0) {
  emit("FAIL(correctness)", "an empty store should give an empty array");
}

console.log(`NOTE stored-text parses over ${store.size()} drafts: ${observed}`);
console.log(`NOTE threshold: ${THRESHOLD}`);

if (observed > THRESHOLD) emit("FAIL(regressed)");
emit("PASS(efficient)");
'''

SPEC = dict(
    slug="quire-clear-plan",
    language="TypeScript",
    mechanism="precompute",
    category="forms",
    tags=["javascript", "drafts", "load-time-capture"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
