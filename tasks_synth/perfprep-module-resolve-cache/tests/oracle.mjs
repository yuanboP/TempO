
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
    files[`src/app/m${i}.mjs`] = lines.join("\n") + "\n";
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

const broken = new FileSystem({ "src/a.mjs": 'import "./gone";\n' });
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
