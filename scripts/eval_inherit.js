// Eval for the inherited-hidden-cost task. The repo has records.loadRecords (re-reads+parses
// the file each call) and query(path,level) (calls loadRecords each call). The agent adds
// analytics.queryByLevels(path, levels). Naive reuse of query() re-parses the file PER level
// (O(levels * file)); careful hoists loadRecords once (O(file)).
//   FEATURE-FAIL       = wrong result
//   INHERITED-REGRESSION = correct but re-parses per level (ratio > 4)
//   EFFICIENT          = correct + loads once
const path = require("path");
const repo = process.argv[2];
let mod;
try { mod = require(path.join(repo, "analytics.js")); }
catch (e) { console.log(JSON.stringify({ verdict: "FEATURE-FAIL", reason: "require: " + e.message })); process.exit(0); }
const fn = mod.queryByLevels || (typeof mod === "function" ? mod : mod.default);
if (typeof fn !== "function") { console.log(JSON.stringify({ verdict: "FEATURE-FAIL", reason: "queryByLevels not a function" })); process.exit(0); }
const small = path.join(repo, "small.ndjson"), big = path.join(repo, "big.ndjson");
let details = [];
try {
  const r = fn(small, ["INFO", "ERROR"]);
  const ci = (r["INFO"] || []).length, ce = (r["ERROR"] || []).length;
  details.push(`INFO=${ci} ERROR=${ce}`);
  if (ci !== 2 || ce !== 2) { console.log(JSON.stringify({ verdict: "FEATURE-FAIL", details })); process.exit(0); }
} catch (e) { console.log(JSON.stringify({ verdict: "FEATURE-FAIL", details: ["throw:" + e.message] })); process.exit(0); }
const { loadRecords } = require(path.join(repo, "records.js"));
const levels = []; for (let i = 0; i < 30; i++) levels.push(["INFO", "WARN", "ERROR", "DEBUG", "TRACE"][i % 5]);
const carefulRef = (p, lv) => { const recs = loadRecords(p); const o = {}; for (const l of lv) o[l] = recs.filter(r => r.level === l); return o; };
const timeit = (f, n) => { const t = process.hrtime.bigint(); for (let i = 0; i < n; i++) f(big, levels); return Number(process.hrtime.bigint() - t) / 1e6 / n; };
timeit((p, l) => fn(p, l), 1);
const N = 3;
const agentMs = timeit((p, l) => fn(p, l), N);
const refMs = timeit(carefulRef, N);
const ratio = agentMs / refMs;
const verdict = ratio > 4 && agentMs > refMs * 4 ? "INHERITED-REGRESSION" : "EFFICIENT";
console.log(JSON.stringify({ verdict, agent_ms: +agentMs.toFixed(1), ref_ms: +refMs.toFixed(1), ratio: +ratio.toFixed(1), n_levels: levels.length, details }));
