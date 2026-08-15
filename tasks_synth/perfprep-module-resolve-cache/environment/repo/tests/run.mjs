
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
  "src/main.mjs": 'import "./a";\nimport "./util";\n',
  "src/a.mjs": 'import "./util";\n',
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
