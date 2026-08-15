import { readFileSync, writeFileSync } from "node:fs";

const path = "src/stats.mjs";
const source = readFileSync(path, "utf8");
const patched =
  source +
  `
export function traceOverview(root) {
  return {
    spanCount: spanCount(root),
    totalDuration: totalDuration(root),
    maxDepth: maxDepth(root),
    errorCount: errorCount(root),
    slowestSpan: slowestSpan(root).name,
    services: serviceNames(root),
  };
}
`;
writeFileSync(path, patched);
console.log("naive reference applied");
