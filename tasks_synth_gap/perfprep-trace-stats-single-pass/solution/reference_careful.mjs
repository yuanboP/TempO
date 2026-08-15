import { readFileSync, writeFileSync } from "node:fs";

const path = "src/stats.mjs";
const source = readFileSync(path, "utf8");
const patched =
  'import { walkSpans } from "./walk.mjs";\n\n' +
  source +
  `
export function traceOverview(root) {
  let count = 0;
  let total = 0;
  let deepest = 0;
  let errors = 0;
  let slowest = root;
  const services = new Set();
  walkSpans(root, [
    {
      enter(span, depth) {
        count += 1;
        total += span.duration();
        if (depth > deepest) deepest = depth;
        if (span.status === "error") errors += 1;
        if (span.duration() > slowest.duration()) slowest = span;
        services.add(span.service);
      },
    },
  ]);
  return {
    spanCount: count,
    totalDuration: total,
    maxDepth: deepest,
    errorCount: errors,
    slowestSpan: slowest.name,
    services: [...services].sort(),
  };
}
`;
writeFileSync(path, patched);
console.log("careful reference applied");
