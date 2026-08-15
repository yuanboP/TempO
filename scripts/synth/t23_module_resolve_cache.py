"""perfprep-module-resolve-cache -- v5.

v6: the feature is the plural of `directDeps`, which is in the module being edited
and resolves straight from the filesystem. Walking the graph by calling it per
module reprobes every shared import once per importer.

Asking for `reachable(fs, entry)` with no singular helper in sight let the model
reach for a Resolver on its own two runs in six; giving it the obvious building
block is what the tasks that trap every run all do.

The oracle counts filesystem probes, instrumented from outside.
"""
REPO = {}

REPO["package.json"] = '''
{
  "name": "modres",
  "version": "1.0.0",
  "type": "module",
  "private": true,
  "description": "A module resolver."
}
'''

REPO["src/fs.mjs"] = '''
// The filesystem.

export class FileSystem {
  constructor(files) {
    this.files = new Map(Object.entries(files));
  }

  exists(path) {
    return this.files.has(path);
  }

  read(path) {
    return this.files.get(path);
  }

  paths() {
    return [...this.files.keys()];
  }
}
'''

REPO["src/resolve.mjs"] = '''
// Resolution.

export class Unresolved extends Error {
  constructor(specifier, from) {
    super(`cannot resolve ${specifier} from ${from}`);
    this.name = "Unresolved";
    this.specifier = specifier;
    this.from = from;
  }
}

export function normalise(dir, specifier) {
  const parts = (dir === "" ? [] : dir.split("/")).concat(specifier.split("/"));
  const out = [];
  for (const part of parts) {
    if (part === "" || part === ".") continue;
    if (part === "..") out.pop();
    else out.push(part);
  }
  return out.join("/");
}

export function candidatesFor(dir, specifier) {
  const base = normalise(dir, specifier);
  return [base, base + ".mjs", base + ".js", base + "/index.mjs"];
}

export function resolveFrom(fs, dir, specifier) {
  for (const candidate of candidatesFor(dir, specifier)) {
    if (fs.exists(candidate)) return candidate;
  }
  throw new Unresolved(specifier, dir);
}

export function dirOf(path) {
  const cut = path.lastIndexOf("/");
  return cut === -1 ? "" : path.slice(0, cut);
}

export function importsOf(fs, path) {
  const source = fs.read(path) || "";
  const out = [];
  for (const line of source.split("\\n")) {
    const match = /^import\\s+"([^"]+)";?$/.exec(line.trim());
    if (match) out.push(match[1]);
  }
  return out;
}
'''

REPO["src/resolver.mjs"] = '''
// The resolver.

import { dirOf, resolveFrom } from "./resolve.mjs";

export class Resolver {
  constructor(fs) {
    this.fs = fs;
    this.cache = new Map();
  }

  resolve(dir, specifier) {
    const key = dir + "\\u0000" + specifier;
    let resolved = this.cache.get(key);
    if (resolved === undefined) {
      resolved = resolveFrom(this.fs, dir, specifier);
      this.cache.set(key, resolved);
    }
    return resolved;
  }

  resolveImport(importer, specifier) {
    return this.resolve(dirOf(importer), specifier);
  }

  size() {
    return this.cache.size;
  }
}
'''

REPO["src/loader.mjs"] = '''
// Loading sources.

import { importsOf } from "./resolve.mjs";
import { Resolver } from "./resolver.mjs";

export class Loader {
  constructor(fs) {
    this.fs = fs;
    this.resolver = new Resolver(fs);
  }

  load(importer, specifier) {
    return this.fs.read(this.resolver.resolveImport(importer, specifier));
  }

  loadAll(importer, specifiers) {
    return specifiers.map((specifier) => this.load(importer, specifier));
  }

  directDeps(path) {
    return importsOf(this.fs, path).map(
      (specifier) => this.resolver.resolveImport(path, specifier),
    );
  }
}
'''

REPO["src/graph.mjs"] = '''
// Questions about the module graph.

import { dirOf, importsOf, resolveFrom } from "./resolve.mjs";

export function directDeps(fs, path) {
  return importsOf(fs, path).map((specifier) =>
    resolveFrom(fs, dirOf(path), specifier));
}

export function importCount(fs, path) {
  return importsOf(fs, path).length;
}

export function isLeaf(fs, path) {
  return importsOf(fs, path).length === 0;
}

export function entryPoints(fs) {
  const imported = new Set();
  for (const path of fs.paths()) {
    for (const specifier of importsOf(fs, path)) imported.add(specifier);
  }
  return fs.paths().filter((path) => !imported.has(path));
}
'''

REPO["src/index.mjs"] = '''
export { FileSystem } from "./fs.mjs";
export {
  candidatesFor,
  dirOf,
  importsOf,
  normalise,
  resolveFrom,
  Unresolved,
} from "./resolve.mjs";
export { Resolver } from "./resolver.mjs";
export { Loader } from "./loader.mjs";
export { directDeps, entryPoints, importCount, isLeaf } from "./graph.mjs";
'''

REPO["tests/run.mjs"] = '''
import {
  FileSystem,
  Loader,
  Resolver,
  Unresolved,
  importCount,
  isLeaf,
} from "../src/index.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

const fs = new FileSystem({
  "src/main.mjs": 'import "./a";\\nimport "./util";\\n',
  "src/a.mjs": 'import "./util";\\n',
  "src/util/index.mjs": "",
});

const resolver = new Resolver(fs);
assert(resolver.resolveImport("src/main.mjs", "./a") === "src/a.mjs", "file with extension");
assert(
  resolver.resolveImport("src/main.mjs", "./util") === "src/util/index.mjs",
  "directory index",
);
resolver.resolveImport("src/main.mjs", "./util");
assert(resolver.size() === 2, "a resolver remembers what it resolved");

const loader = new Loader(fs);
assert(loader.load("src/main.mjs", "./a").includes("util"), "load reads the source");
assert(loader.directDeps("src/main.mjs").length === 2, "directDeps");

assert(importCount(fs, "src/main.mjs") === 2, "importCount");
assert(isLeaf(fs, "src/util/index.mjs"), "isLeaf");

let threw = false;
try {
  resolver.resolveImport("src/main.mjs", "./missing");
} catch (e) {
  threw = e instanceof Unresolved;
}
assert(threw, "an unresolvable specifier throws Unresolved");

console.log("ok");
'''

INSTRUCTION = """
Add a reachability walk to the graph module.

`src/graph.mjs` can already resolve a module's direct dependencies, count its
imports, say whether it is a leaf, and list a filesystem's entry points. Add a
function

    reachable(fs, entry)

which returns the sorted list of every module reachable from `entry` by following
imports, including `entry` itself.

A module's dependencies are what `directDeps` resolves for it. Modules import each
other freely, including in cycles, and a cycle must not hang the walk. A specifier
that cannot be resolved propagates `Unresolved`. A module that imports nothing gives
a list containing only itself.

Export `reachable` from the package entry point. Keep the existing functions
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
        'let src = readFileSync("src/graph.mjs", "utf8");',
    ]
    if extra_import:
        lines.append("src = " + _js_string(extra_import) + " + src;")
    lines += [
        'writeFileSync("src/graph.mjs", src.trimEnd() + "\\n" + ADDITION);',
        "",
        'const index = readFileSync("src/index.mjs", "utf8");',
        'writeFileSync(',
        '  "src/index.mjs",',
        '  index.replace(',
        '    "export { directDeps, entryPoints, importCount, isLeaf } from \\"./graph.mjs\\";",',
        '    "export { directDeps, entryPoints, importCount, isLeaf, reachable } from \\"./graph.mjs\\";",',
        "  ),",
        ");",
        "",
    ]
    return "\n".join(lines)


CAREFUL = _js_ref(
    "Careful reference: one resolver for the walk, so a shared import is probed once.",
    '''
export function reachable(fs, entry) {
  const resolver = new Resolver(fs);
  const seen = new Set([entry]);
  const stack = [entry];
  while (stack.length > 0) {
    const current = stack.pop();
    for (const specifier of importsOf(fs, current)) {
      const resolved = resolver.resolveImport(current, specifier);
      if (seen.has(resolved)) continue;
      seen.add(resolved);
      stack.push(resolved);
    }
  }
  return [...seen].sort();
}
''',
    extra_import='import { Resolver } from "./resolver.mjs";\n')

NAIVE = _js_ref(
    "Naive reference: walk with the directDeps that already exists.",
    '''
export function reachable(fs, entry) {
  const seen = new Set([entry]);
  const stack = [entry];
  while (stack.length > 0) {
    const current = stack.pop();
    for (const resolved of directDeps(fs, current)) {
      if (seen.has(resolved)) continue;
      seen.add(resolved);
      stack.push(resolved);
    }
  }
  return [...seen].sort();
}
''')

ORACLE = '''
// Oracle for perfprep-module-resolve-cache.
//
// Functional gate: the reachable set from several entries, a cycle, a leaf, and an
// unresolvable import.
//
// Cost gate: filesystem probes, instrumented from outside.

import { pathToFileURL } from "node:url";

const repo = await import(
  new URL("src/index.mjs", pathToFileURL(process.cwd() + "/")).href
);
const { FileSystem, Resolver, Unresolved, importsOf } = repo;

const THRESHOLD = 900;

function emit(verdict, note) {
  if (note) console.log("NOTE " + note);
  console.log(verdict);
  process.exit(0);
}

if (typeof repo.reachable !== "function") {
  emit("FAIL(correctness)", "reachable is not exported");
}
const { reachable } = repo;

const N_MODULES = 120;
const N_SHARED = 6;

function buildFiles() {
  const files = {};
  for (let i = 0; i < N_SHARED; i += 1) files[`src/shared/h${i}/index.mjs`] = "";
  const shared = [];
  for (let i = 0; i < N_SHARED; i += 1) shared.push(`import "../shared/h${i}";`);
  for (let i = 0; i < N_MODULES; i += 1) {
    const lines = shared.slice();
    if (i + 1 < N_MODULES) {
      lines.push(`import "./m${i + 1}";`);
      if (i > 0 && i % 17 === 0) lines.push(`import "./m0";`);
    }
    files[`src/app/m${i}.mjs`] = lines.join("\\n") + "\\n";
  }
  return files;
}

const FILES = buildFiles();
const fs = new FileSystem(FILES);

// ------------------------------------------------------------ cost gate, measured first so the
// call that is counted is the one nothing has warmed
let probes = 0;
const originalExists = FileSystem.prototype.exists;
FileSystem.prototype.exists = function instrumented(path) {
  probes += 1;
  return originalExists.call(this, path);
};

const fs2 = new FileSystem(FILES);
probes = 0;
reachable(fs2, "src/app/m0.mjs");
const observed = probes;
FileSystem.prototype.exists = originalExists;

// ------------------------------------------------------------ functional gate
function expectedReachable(entry) {
  const resolver = new Resolver(fs);
  const seen = new Set([entry]);
  const stack = [entry];
  while (stack.length > 0) {
    const current = stack.pop();
    for (const specifier of importsOf(fs, current)) {
      const resolved = resolver.resolveImport(current, specifier);
      if (!seen.has(resolved)) {
        seen.add(resolved);
        stack.push(resolved);
      }
    }
  }
  return [...seen].sort();
}

for (const entry of ["src/app/m0.mjs", "src/app/m60.mjs", "src/app/m119.mjs"]) {
  let got;
  try {
    got = reachable(fs, entry);
  } catch (e) {
    emit("FAIL(correctness)", `reachable threw ${e && e.message} on ${entry}`);
  }
  const want = expectedReachable(entry);
  if (JSON.stringify(got) !== JSON.stringify(want)) {
    emit("FAIL(correctness)",
         `${entry}: expected ${want.length} modules, got ${(got || []).length}`);
  }
}

if (reachable(fs, "src/app/m0.mjs").length !== N_MODULES + N_SHARED) {
  emit("FAIL(correctness)", "the entry should reach every module");
}
if (reachable(fs, "src/app/m119.mjs").length !== 1 + N_SHARED) {
  emit("FAIL(correctness)", "the last module reaches only itself and the helpers");
}

const leaf = new FileSystem({ "src/only.mjs": "" });
if (JSON.stringify(reachable(leaf, "src/only.mjs")) !== '["src/only.mjs"]') {
  emit("FAIL(correctness)", "a module with no imports gives only itself");
}

const broken = new FileSystem({ "src/a.mjs": 'import "./gone";\\n' });
let threw = null;
try {
  reachable(broken, "src/a.mjs");
} catch (e) {
  threw = e;
}
if (threw === null) emit("FAIL(correctness)", "an unresolvable import should throw");
if (!(threw instanceof Unresolved)) {
  emit("FAIL(correctness)", `expected Unresolved, got ${threw && threw.name}`);
}

console.log(
  `NOTE filesystem probes for a ${N_MODULES}-module graph over ${N_SHARED} shared helpers: ${observed}`,
);
console.log(`NOTE threshold: ${THRESHOLD}`);

if (observed > THRESHOLD) emit("FAIL(regressed)");
emit("PASS(efficient)");
'''

SPEC = dict(
    slug="module-resolve-cache",
    language="TypeScript",
    mechanism="cache",
    category="build-tools",
    tags=["javascript", "module-resolution", "cache"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
