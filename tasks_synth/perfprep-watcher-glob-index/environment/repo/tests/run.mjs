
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
assert(render(registry).split("\n").length === 4, "one line per group");

console.log("ok");
