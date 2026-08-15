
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
