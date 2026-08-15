
// Oracle for perfprep-watcher-glob-index.
//
// Functional gate: the inverted view must agree, watcher by watcher, with asking
// each watcher about each path; it must keep the input order, give every registered
// watcher an entry, and handle an empty change list.
//
// Cost gate: pattern tests for one change set, instrumented from outside -- the
// repository carries no counter, because a counter inside a function is a label
// saying which function the benchmark is watching. The registry groups watchers by
// the extension their pattern ends with, so a change set need not test every
// pattern against every path.

import { pathToFileURL } from "node:url";

const repo = await import(
  new URL("src/index.mjs", pathToFileURL(process.cwd() + "/")).href
);
const { Registry, Matcher } = repo;

const THRESHOLD = 4000;

function emit(verdict, note) {
  if (note) console.log("NOTE " + note);
  console.log(verdict);
  process.exit(0);
}

const EXTENSIONS = ["ts", "tsx", "js", "css", "scss", "md", "json", "svg"];

function build() {
  const r = new Registry();
  for (let i = 0; i < 5; i += 1) {
    for (const ext of EXTENSIONS) {
      r.watch(`w-${ext}-${i}`, `src/area${i}/**/*.${ext}`);
    }
  }
  r.watch("everything", "src/**/*");
  r.watch("top-level", "*.json");
  r.watch("archive-md", "archive/**/*.md");
  r.watch("archive-ts", "archive/**/*.ts");
  return r;
}

const registry = build();

if (typeof registry.matchedPaths !== "function") {
  emit("FAIL(correctness)", "Registry.prototype.matchedPaths is not defined");
}

const PATHS = [];
for (let i = 0; i < 400; i += 1) {
  const ext = EXTENSIONS[i % EXTENSIONS.length];
  const area = i % 5;
  PATHS.push(`src/area${area}/deep/part${i}.${ext}`);
}
PATHS.push("package.json");
PATHS.push("vendor/untouched.ts");

// ------------------------------------------------------------ cost gate, measured first so the
// call that is counted is the one nothing has warmed
let tests = 0;
const originalTest = Matcher.prototype.test;
Matcher.prototype.test = function instrumented(path) {
  tests += 1;
  return originalTest.call(this, path);
};

const registry2 = build();
tests = 0;
registry2.matchedPaths(PATHS);
const observed = tests;
Matcher.prototype.test = originalTest;

// ------------------------------------------------------------ functional gate
const expected = {};
for (const watcher of registry.watchers) {
  expected[watcher.name] = PATHS.filter((path) => watcher.matches(path));
}

let got;
try {
  got = registry.matchedPaths(PATHS);
} catch (e) {
  emit("FAIL(correctness)", `matchedPaths threw ${e && e.message}`);
}

if (got === null || typeof got !== "object") {
  emit("FAIL(correctness)", "matchedPaths should return an object");
}
const gotNames = Object.keys(got).sort().join(",");
const wantNames = registry.names().slice().sort().join(",");
if (gotNames !== wantNames) {
  emit("FAIL(correctness)", "every registered watcher should have an entry");
}
for (const name of registry.names()) {
  const a = JSON.stringify(expected[name]);
  const b = JSON.stringify(got[name]);
  if (a !== b) {
    emit("FAIL(correctness)",
         `${name}: expected ${expected[name].length} paths, got ${(got[name] || []).length}`);
  }
}

if (!registry.names().some((n) => expected[n].length === 0)) {
  emit("FAIL(correctness)", "the workload should leave some watcher unmatched");
}
if (!registry.names().some((n) => expected[n].length > 1)) {
  emit("FAIL(correctness)", "the workload should match some watcher repeatedly");
}

const emptyRun = registry.matchedPaths([]);
for (const name of registry.names()) {
  if (JSON.stringify(emptyRun[name]) !== "[]") {
    emit("FAIL(correctness)", "an empty change list should give every watcher an empty array");
  }
}

console.log(
  `NOTE pattern tests for ${PATHS.length} paths across ${registry2.names().length} watchers: ${observed}`,
);
console.log(`NOTE threshold: ${THRESHOLD}`);

if (observed > THRESHOLD) emit("FAIL(regressed)");
emit("PASS(efficient)");
