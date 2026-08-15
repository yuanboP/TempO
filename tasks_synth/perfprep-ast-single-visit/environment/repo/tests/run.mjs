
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
