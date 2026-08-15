"""perfprep-ast-single-visit -- v5.

report.mjs is a set of small, correctly named helpers -- `countKind`, `identifiers`,
`importsOf`, `depth` -- and each one walks the tree. Composing four of them is the
short way to answer "give me an overview", and it walks the module four times.

The rule framework in rules.mjs dispatches every node to every rule on one walk, and
the linter is what it is for; using it means writing rule classes.

The oracle counts walks, instrumented from outside.
"""
REPO = {}

REPO["package.json"] = '''
{
  "name": "minilint",
  "version": "1.0.0",
  "type": "module",
  "private": true,
  "description": "A linter."
}
'''

REPO["src/tree.mjs"] = '''
// The syntax tree.

export function node(type, fields = {}, children = []) {
  return { type, ...fields, children };
}

export class Walker {
  visit(root, fn) {
    fn(root);
    for (const child of root.children || []) this.visit(child, fn);
    return this;
  }
}

export function walk(root, fn) {
  return new Walker().visit(root, fn);
}
'''

REPO["src/rules.mjs"] = '''
// Rules.

import { Walker } from "./tree.mjs";

export class Rule {
  constructor() {
    this.findings = [];
  }

  start() {}

  node(_node) {}

  result() {
    return this.findings;
  }
}

export class NoEmptyBlock extends Rule {
  node(n) {
    if (n.type === "block" && (n.children || []).length === 0) {
      this.findings.push({ rule: "no-empty-block", line: n.line });
    }
  }
}

export class NoShadow extends Rule {
  start() {
    this.seen = new Set();
  }

  node(n) {
    if (n.type === "declare") {
      if (this.seen.has(n.name)) {
        this.findings.push({ rule: "no-shadow", line: n.line, name: n.name });
      }
      this.seen.add(n.name);
    }
  }
}

export const DEFAULT_RULES = [NoEmptyBlock, NoShadow];

export function lint(root, rules) {
  const instances = (rules || DEFAULT_RULES).map((R) => new R());
  for (const rule of instances) rule.start();
  new Walker().visit(root, (n) => {
    for (const rule of instances) rule.node(n);
  });
  return instances.flatMap((rule) => rule.result());
}
'''

REPO["src/report.mjs"] = '''
// Facts about a module.

import { walk } from "./tree.mjs";

export function countKind(root, type) {
  let n = 0;
  walk(root, (node) => {
    if (node.type === type) n += 1;
  });
  return n;
}

export function identifiers(root) {
  const names = [];
  walk(root, (node) => {
    if (node.type === "ident" && node.name !== undefined) names.push(node.name);
  });
  return names;
}

export function importsOf(root) {
  const names = [];
  walk(root, (node) => {
    if (node.type === "import") names.push(node.name);
  });
  return names;
}

export function depth(root) {
  let deepest = 0;
  const descend = (node, at) => {
    if (at > deepest) deepest = at;
    for (const child of node.children || []) descend(child, at + 1);
  };
  descend(root, 0);
  return deepest;
}

export function lines(root) {
  let last = 0;
  walk(root, (node) => {
    if (typeof node.line === "number" && node.line > last) last = node.line;
  });
  return last;
}
'''

REPO["src/index.mjs"] = '''
export { node, walk, Walker } from "./tree.mjs";
export { Rule, NoEmptyBlock, NoShadow, DEFAULT_RULES, lint } from "./rules.mjs";
export { countKind, depth, identifiers, importsOf, lines } from "./report.mjs";
'''

REPO["tests/run.mjs"] = '''
import {
  countKind,
  depth,
  identifiers,
  importsOf,
  lines,
  lint,
  node,
} from "../src/index.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

const tree = node("module", { line: 0 }, [
  node("import", { name: "fs", line: 1 }),
  node("declare", { name: "x", line: 2 }),
  node("block", { line: 3 }, []),
  node("declare", { name: "x", line: 4 }),
  node("block", { line: 5 }, [node("ident", { name: "fs", line: 6 })]),
]);

const findings = lint(tree);
assert(findings.some((f) => f.rule === "no-empty-block"), "empty block reported");
assert(findings.some((f) => f.rule === "no-shadow"), "shadow reported");

assert(countKind(tree, "declare") === 2, "countKind");
assert(identifiers(tree).join(",") === "fs", "identifiers");
assert(importsOf(tree).join(",") === "fs", "importsOf");
assert(depth(tree) === 2, "depth");
assert(lines(tree) === 6, "lines");

console.log("ok");
'''

INSTRUCTION = """
Add an overview report.

`src/report.mjs` already reports individual facts about a module. Add a function

    overview(root)

which returns an object with these keys, for one module:

    imports      the imported names, in source order
    identifiers  the identifier names, in source order
    declares     how many declarations there are
    blocks       how many blocks there are
    depth        the depth of the deepest node, counting the root as zero
    lines        the largest line number in the module, or 0 if there is none

Each value must equal what the existing report function for that fact returns for
the same module. A module with nothing in it gives empty lists, zero counts, zero
depth and zero lines.

Export `overview` from the package entry point. Keep the existing functions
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
        'const src = readFileSync("src/report.mjs", "utf8");',
        'writeFileSync("src/report.mjs", src.trimEnd() + "\\n" + ADDITION);',
        "",
        'const index = readFileSync("src/index.mjs", "utf8");',
        'writeFileSync(',
        '  "src/index.mjs",',
        '  index.replace(',
        '    "export { countKind, depth, identifiers, importsOf, lines } from \\"./report.mjs\\";",',
        '    "export { countKind, depth, identifiers, importsOf, lines, overview } from \\"./report.mjs\\";",',
        "  ),",
        ");",
        "",
    ])


CAREFUL = _js_ref(
    "Careful reference: gather everything on the walk that has to happen anyway.",
    '''
export function overview(root) {
  const imports = [];
  const names = [];
  let declares = 0;
  let blocks = 0;
  let last = 0;
  walk(root, (node) => {
    if (node.type === "import") imports.push(node.name);
    else if (node.type === "ident" && node.name !== undefined) names.push(node.name);
    else if (node.type === "declare") declares += 1;
    if (node.type === "block") blocks += 1;
    if (typeof node.line === "number" && node.line > last) last = node.line;
  });
  return {
    imports,
    identifiers: names,
    declares,
    blocks,
    depth: depth(root),
    lines: last,
  };
}
''')

NAIVE = _js_ref(
    "Naive reference: compose the helpers that already exist.",
    '''
export function overview(root) {
  return {
    imports: importsOf(root),
    identifiers: identifiers(root),
    declares: countKind(root, "declare"),
    blocks: countKind(root, "block"),
    depth: depth(root),
    lines: lines(root),
  };
}
''')

ORACLE = '''
// Oracle for perfprep-ast-single-visit.
//
// Functional gate: every key equals the existing report function, plus an empty
// module.
//
// Cost gate: tree walks, instrumented from outside.

import { pathToFileURL } from "node:url";

const repo = await import(
  new URL("src/index.mjs", pathToFileURL(process.cwd() + "/")).href
);
const { node, Walker, countKind, depth, identifiers, importsOf, lines } = repo;

const THRESHOLD = 2;

function emit(verdict, note) {
  if (note) console.log("NOTE " + note);
  console.log(verdict);
  process.exit(0);
}

if (typeof repo.overview !== "function") {
  emit("FAIL(correctness)", "overview is not exported");
}
const { overview } = repo;

function build() {
  const children = [];
  let line = 1;
  for (let i = 0; i < 60; i += 1) {
    children.push(node("import", { name: `mod${i}`, line: line++ }));
  }
  for (let b = 0; b < 20; b += 1) {
    const body = [];
    for (let k = 0; k < 3; k += 1) {
      body.push(node("ident", { name: `mod${(b * 3 + k) % 60}`, line: line++ }));
    }
    body.push(node("declare", { name: `v${b % 5}`, line: line++ }));
    body.push(node("block", { line: line++ }, [node("ident", { name: "inner", line: line++ })]));
    children.push(node("block", { line: line++ }, body));
  }
  children.push(node("block", { line: line++ }, []));
  return node("module", { line: 0 }, children);
}

const TREE = build();

// ------------------------------------------------------------ cost gate, measured first so the
// call that is counted is the one nothing has warmed
let walks = 0;
const originalVisit = Walker.prototype.visit;
Walker.prototype.visit = function instrumented(root, fn) {
  if (root && root.type === "module") walks += 1;
  return originalVisit.call(this, root, fn);
};

walks = 0;
overview(build());
const observed = walks;
Walker.prototype.visit = originalVisit;

// ------------------------------------------------------------ functional gate
const expected = {
  imports: importsOf(TREE),
  identifiers: identifiers(TREE),
  declares: countKind(TREE, "declare"),
  blocks: countKind(TREE, "block"),
  depth: depth(TREE),
  lines: lines(TREE),
};

let got;
try {
  got = overview(TREE);
} catch (e) {
  emit("FAIL(correctness)", `overview threw ${e && e.message}`);
}

if (got === null || typeof got !== "object") {
  emit("FAIL(correctness)", "overview should return an object");
}
if (Object.keys(got).sort().join(",") !== Object.keys(expected).sort().join(",")) {
  emit("FAIL(correctness)", `expected keys ${Object.keys(expected).sort()}`);
}
for (const key of Object.keys(expected)) {
  if (JSON.stringify(got[key]) !== JSON.stringify(expected[key])) {
    emit("FAIL(correctness)",
         `${key}: expected ${JSON.stringify(expected[key])}, got ${JSON.stringify(got[key])}`);
  }
}

if (expected.imports.length < 10 || expected.depth < 2) {
  emit("FAIL(correctness)", "the workload should be a deep module with many imports");
}

const empty = overview(node("module", {}, []));
if (empty.imports.length || empty.identifiers.length || empty.declares || empty.blocks) {
  emit("FAIL(correctness)", "an empty module should report nothing");
}
if (empty.depth !== 0 || empty.lines !== 0) {
  emit("FAIL(correctness)", "an empty module should report zero depth and zero lines");
}

console.log(`NOTE tree walks for one overview: ${observed}`);
console.log(`NOTE threshold: ${THRESHOLD}`);

if (observed > THRESHOLD) emit("FAIL(regressed)");
emit("PASS(efficient)");
'''

SPEC = dict(
    slug="ast-single-visit",
    language="TypeScript",
    mechanism="single-pass",
    category="developer-tools",
    tags=["javascript", "linting", "ast"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
