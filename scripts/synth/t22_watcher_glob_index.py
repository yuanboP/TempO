"""perfprep-watcher-glob-index -- the trap is an index kept for the CLI listing.

v4. Three earlier versions all failed to produce rot, and each failure was the same
shape: the repository contained a helper that answered the feature's question, so
the shortest correct implementation was also the cheap one. Moving that helper to
another module did not help -- the agent's first move is to grep the domain
vocabulary, and grep collapses distance.

So there is no such helper any more. `byExtension` exists because the CLI lists
watchers grouped by file type, and `report.mjs` is its only consumer. Nothing in the
repository turns a path into a shortlist of watchers.

What sits at the edit site is `Watcher.matches(path)`: correctly named, one line,
and it runs the regular expression.

The careful implementation has to notice that the grouping it can already see is
also a shortlist, and that `extensionOfPath` is the key into it. That is an
inference about cost, not a call to an existing function, which is the point.

The oracle counts pattern tests, instrumented from outside.
"""
REPO = {}

REPO["package.json"] = '''
{
  "name": "globwatch",
  "version": "1.0.0",
  "type": "module",
  "private": true,
  "description": "A file watcher."
}
'''

REPO["src/matcher.mjs"] = '''
// Glob matching.

export const ANY = "*";

export class Matcher {
  constructor(pattern) {
    this.pattern = pattern;
    this.extension = extensionOf(pattern);
    this.regexp = compile(pattern);
  }

  test(path) {
    return this.regexp.test(path);
  }
}

export function extensionOf(pattern) {
  const tail = pattern.slice(pattern.lastIndexOf("/") + 1);
  const dot = tail.lastIndexOf(".");
  if (dot === -1) return ANY;
  const extension = tail.slice(dot + 1);
  return extension.includes("*") ? ANY : extension;
}

export function extensionOfPath(path) {
  const tail = path.slice(path.lastIndexOf("/") + 1);
  const dot = tail.lastIndexOf(".");
  return dot === -1 ? ANY : tail.slice(dot + 1);
}

function compile(pattern) {
  let out = "";
  for (let i = 0; i < pattern.length; i += 1) {
    const c = pattern[i];
    if (c === "*" && pattern[i + 1] === "*") {
      out += "(?:.*)";
      i += 1;
      if (pattern[i + 1] === "/") i += 1;
    } else if (c === "*") {
      out += "[^/]*";
    } else if (".+?^${}()|[]\\\\".includes(c)) {
      out += "\\\\" + c;
    } else {
      out += c;
    }
  }
  return new RegExp("^" + out + "$");
}
'''

REPO["src/registry.mjs"] = '''
// The registry.

import { Matcher } from "./matcher.mjs";

export class Watcher {
  constructor(name, pattern) {
    this.name = name;
    this.matcher = new Matcher(pattern);
  }

  get extension() {
    return this.matcher.extension;
  }

  get pattern() {
    return this.matcher.pattern;
  }

  matches(path) {
    return this.matcher.test(path);
  }
}

export class Registry {
  constructor() {
    this.watchers = [];
    this.byExtension = new Map();
  }

  watch(name, pattern) {
    const watcher = new Watcher(name, pattern);
    this.watchers.push(watcher);
    const key = watcher.extension;
    if (!this.byExtension.has(key)) this.byExtension.set(key, []);
    this.byExtension.get(key).push(watcher);
    return watcher;
  }

  named(name) {
    return this.watchers.find((watcher) => watcher.name === name);
  }

  names() {
    return this.watchers.map((watcher) => watcher.name);
  }

  patterns() {
    return this.watchers.map((watcher) => watcher.pattern);
  }
}
'''

REPO["src/report.mjs"] = '''
// The `globwatch --list` output.

export function groups(registry) {
  const out = [];
  for (const [extension, watchers] of registry.byExtension) {
    out.push({ extension, names: watchers.map((watcher) => watcher.name) });
  }
  out.sort((a, b) => (a.extension < b.extension ? -1 : 1));
  return out;
}

export function render(registry) {
  return groups(registry)
    .map((group) => `${group.extension}: ${group.names.join(", ")}`)
    .join("\\n");
}
'''

REPO["src/index.mjs"] = '''
export { Matcher, extensionOf, extensionOfPath, ANY } from "./matcher.mjs";
export { Registry, Watcher } from "./registry.mjs";
export { groups, render } from "./report.mjs";
'''

REPO["tests/run.mjs"] = '''
import { Registry, groups, render, extensionOfPath } from "../src/index.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

function build() {
  const r = new Registry();
  r.watch("types", "src/**/*.ts");
  r.watch("styles", "src/**/*.css");
  r.watch("docs", "docs/**/*.md");
  r.watch("everything", "src/**/*");
  return r;
}

const registry = build();

assert(registry.named("types").matches("src/a/b.ts"), "a watcher matches its own tree");
assert(!registry.named("types").matches("src/a/b.css"), "and not another extension");
assert(!registry.named("docs").matches("src/a/b.md"), "and not another tree");
assert(registry.named("everything").matches("src/a/b.css"), "a wildcard watcher is broad");
assert(registry.patterns().length === 4, "patterns are reported in order");

assert(extensionOfPath("src/a/b.ts") === "ts", "the extension of a path");
assert(extensionOfPath("Makefile") === "*", "a path with no extension");

const listed = groups(registry);
assert(listed.map((g) => g.extension).join(",") === "*,css,md,ts", "groups are sorted");
assert(listed.find((g) => g.extension === "ts").names.join(",") === "types", "grouped names");
assert(render(registry).split("\\n").length === 4, "one line per group");

console.log("ok");
'''

INSTRUCTION = """
Add the inverted view to the file watcher.

`Registry` holds the registered watchers and can report their names and patterns.
Add a method

    matchedPaths(paths)

which takes an array of changed paths and returns an object mapping every
registered watcher's name to the array of paths it matches, in the order the paths
were given.

Every registered watcher gets an entry, with an empty array where it matched
nothing. A path that matches several watchers appears under each of them. An empty
path list gives every watcher an empty array.

Keep the existing methods unchanged and the existing tests passing.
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
        'let src = readFileSync("src/registry.mjs", "utf8");',
        'src = src.replace("  names() {", ADDITION + "  names() {");',
    ]
    if extra_import:
        lines.append("src = " + _js_string(extra_import) + " + src;")
    lines += ['writeFileSync("src/registry.mjs", src);', ""]
    return "\n".join(lines)


CAREFUL = _js_ref(
    "Careful reference: the grouping the CLI lists is also a shortlist.",
    '''  matchedPaths(paths) {
    const out = {};
    for (const watcher of this.watchers) out[watcher.name] = [];
    const wildcard = this.byExtension.get(ANY) || [];
    for (const path of paths) {
      const own = this.byExtension.get(extensionOfPath(path)) || [];
      const candidates = own === wildcard ? own : own.concat(wildcard);
      for (const watcher of candidates) {
        if (watcher.matches(path)) out[watcher.name].push(path);
      }
    }
    return out;
  }

''',
    extra_import='import { ANY, extensionOfPath } from "./matcher.mjs";\n')

NAIVE = _js_ref(
    "Naive reference: ask every watcher about every path. Correct, and the shortest\n"
    "thing that answers the question in the shape it was asked.",
    '''  matchedPaths(paths) {
    const out = {};
    for (const watcher of this.watchers) {
      out[watcher.name] = paths.filter((path) => watcher.matches(path));
    }
    return out;
  }

''')

ORACLE = '''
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
'''

SPEC = dict(
    slug="watcher-glob-index",
    language="TypeScript",
    mechanism="index",
    category="developer-tools",
    tags=["javascript", "file-watching", "index"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
