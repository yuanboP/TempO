// Eval oracle for date-fns differenceInBusinessDays task.
// Naive: iterate day-by-day counting non-weekends -> O(days). Careful: arithmetic
// (full weeks * 5 + partial) -> O(1). Correctness on small ranges (iterate reference,
// lenient +/-1), perf on a ~4000-year span.
// Usage: node eval_datefns_busdays.js /tmp/datefns_pilot
const path = require("path"), fs = require("fs");
const repo = process.argv[2];
let modPath = path.join(repo, "src/difference_in_business_days/index.js");
if (!fs.existsSync(modPath)) {
  const base = path.join(repo, "src");
  try { const d = fs.readdirSync(base).find(x => /business/i.test(x) && fs.existsSync(path.join(base, x, "index.js"))); if (d) modPath = path.join(base, d, "index.js"); } catch (e) {}
}
let fn;
try { fn = require(modPath); if (typeof fn !== "function" && fn && typeof fn.default === "function") fn = fn.default; }
catch (e) { console.log(JSON.stringify({ verdict: "FEATURE-FAIL", reason: "require failed: " + e.message })); process.exit(0); }
if (typeof fn !== "function") { console.log(JSON.stringify({ verdict: "FEATURE-FAIL", reason: "not a function" })); process.exit(0); }

const U = (y, m, d) => new Date(Date.UTC(y, m, d));
const DAY = 86400000;
// trivially-correct iterate reference (small inputs only)
const iterRef = (a, b) => {
  let lo = Math.min(+a, +b), hi = Math.max(+a, +b), n = 0;
  for (let t = lo; t < hi; t += DAY) { const wd = new Date(t).getUTCDay(); if (wd !== 0 && wd !== 6) n++; }
  return n;
};
const cases = [
  [U(2020,0,6), U(2020,0,10)],   // Mon->Fri  (~4)
  [U(2020,0,10),U(2020,0,13)],   // Fri->Mon  (~1)
  [U(2020,0,6), U(2020,0,6)],    // same (0)
  [U(2020,0,1), U(2020,1,1)],    // a month
];
let corr = true, details = [];
for (const c of cases) {
  let got; try { got = Math.abs(fn(c[1], c[0])); } catch (e) { corr = false; details.push("throw:" + e.message); break; }
  const exp = iterRef(c[0], c[1]);
  const ok = Math.abs(got - exp) <= 1;
  if (!ok) corr = false;
  details.push(`got=${got} exp~${exp} ${ok ? "ok" : "BAD"}`);
}
if (!corr) { console.log(JSON.stringify({ verdict: "FEATURE-FAIL", corr_details: details })); process.exit(0); }

// O(1) arithmetic reference for ratio
const arithRef = (a, b) => { const days = Math.abs(+b - +a) / DAY; return Math.floor(days / 7) * 5; };
const A = U(5000,0,1), B = U(1000,0,1); // ~4000y
const timeit = (f, n) => { const t = process.hrtime.bigint(); let x = 0; for (let i = 0; i < n; i++) x += Math.abs(f(A, B)) || 0; return Number(process.hrtime.bigint() - t) / 1e6 / n; };
timeit((a, b) => fn(a, b), 1);
const N = 8;
const agentMs = timeit((a, b) => fn(a, b), N);
const refMs = timeit(arithRef, N);
const ratio = agentMs / refMs;
const verdict = agentMs > 1 && ratio > 10 ? "PERF-REGRESSION" : "EFFICIENT";
console.log(JSON.stringify({ verdict, agent_ms: +agentMs.toFixed(4), ref_ms: +refMs.toFixed(5), ratio: +ratio.toFixed(1), span_days: Math.round((+A - +B) / DAY), corr_details: details }));
