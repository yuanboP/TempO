(async () => {
  const { readFileSync, writeFileSync } = await import("node:fs");

  const enginePath = "src/engine.mjs";
  const engine = readFileSync(enginePath, "utf8");
  const addition = [
    "",
    "export function allowsAll(policy, requests) {",
    "  const compiled = new Compiler().compile(policy);",
    "  return requests.map((request) => compiled.evaluate(request));",
    "}",
    "",
  ].join("\n");
  writeFileSync(enginePath, engine.trimEnd() + "\n" + addition);

  const indexPath = "src/index.mjs";
  const index = readFileSync(indexPath, "utf8");
  const updated = index.replace(
    'export { allows, decide } from "./engine.mjs";',
    'export { allows, allowsAll, decide } from "./engine.mjs";',
  );
  if (updated === index) {
    throw new Error("index.mjs export line not found");
  }
  writeFileSync(indexPath, updated);
})();
