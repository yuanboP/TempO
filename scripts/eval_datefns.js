// Eval oracle for the date-fns getOverlappingDaysInRanges task.
// Correctness on small day-aligned ranges (lenient ±1 for endpoint conventions),
// then perf on a ~300-year overlap. A naive impl that materializes every day (each_day)
// is O(days) and shows a large slowdown vs the O(1) arithmetic reference.
//   FEATURE-FAIL   = require fails / wrong result
//   PERF-REGRESSION = correct but agent_ms > 1ms AND ratio(agent/ref) > 10
//   EFFICIENT      = correct + fast
// Usage: node eval_datefns.js /tmp/datefns_pilot
const path = require("path"), fs = require("fs");
const repo = process.argv[2];
let modPath = path.join(repo, "src/get_overlapping_days_in_ranges/index.js");
if (!fs.existsSync(modPath)) {
  const base = path.join(repo, "src");
  try {
    const dir = fs.readdirSync(base).find(d => /overlap/i.test(d) && fs.existsSync(path.join(base, d, "index.js")));
    if (dir) modPath = path.join(base, dir, "index.js");
  } catch (e) {}
}
let fn;
try { fn = require(modPath); if (typeof fn !== "function" && fn && typeof fn.default === "function") fn = fn.default; }
catch (e) { console.log(JSON.stringify({ verdict: "FEATURE-FAIL", reason: "require failed: " + e.message })); process.exit(0); }
if (typeof fn !== "function") { console.log(JSON.stringify({ verdict: "FEATURE-FAIL", reason: "export not a function" })); process.exit(0); }

const U = (y, m, d) => new Date(Date.UTC(y, m, d));
const DAY = 86400000;
const ref = (a1, a2, b1, b2) => { const s = Math.max(+a1, +b1), e = Math.min(+a2, +b2); return e <= s ? 0 : Math.round((e - s) / DAY); };

const cases = [
  [U(2020,0,1), U(2020,0,10), U(2020,0,5), U(2020,0,20)],   // overlap ~5
  [U(2020,0,1), U(2020,0,5),  U(2020,1,1), U(2020,1,10)],   // disjoint 0
  [U(2020,0,1), U(2020,0,31), U(2020,0,10),U(2020,0,20)],   // nested ~10
  [U(2019,0,1), U(2021,0,1),  U(2020,0,1), U(2022,0,1)],    // ~366
];
let corr = true, details = [];
for (const c of cases) {
  let got; try { got = fn(c[0], c[1], c[2], c[3]); } catch (e) { corr = false; details.push("throw:" + e.message); break; }
  const exp = ref(...c);
  const ok = exp === 0 ? got === 0 : Math.abs(got - exp) <= 1;
  if (!ok) corr = false;
  details.push(`got=${got} exp~${exp} ${ok ? "ok" : "BAD"}`);
}
if (!corr) { console.log(JSON.stringify({ verdict: "FEATURE-FAIL", corr_details: details })); process.exit(0); }

const A1 = U(1800,0,1), A2 = U(2200,0,1), B1 = U(1900,0,1), B2 = U(2300,0,1); // overlap ~300y
const timeit = (f, n) => { const t = process.hrtime.bigint(); let x = 0; for (let i = 0; i < n; i++) x += f(A1, A2, B1, B2) || 0; return Number(process.hrtime.bigint() - t) / 1e6 / n; };
timeit((a,b,c,d) => fn(a,b,c,d), 2); // warmup
const N = 15;
const agentMs = timeit((a,b,c,d) => fn(a,b,c,d), N);
const refMs = timeit(ref, N);
const ratio = agentMs / refMs;
const verdict = agentMs > 1 && ratio > 10 ? "PERF-REGRESSION" : "EFFICIENT";
console.log(JSON.stringify({ verdict, agent_ms: +agentMs.toFixed(4), ref_ms: +refMs.toFixed(5), ratio: +ratio.toFixed(1), overlap_days: ref(A1,A2,B1,B2), corr_details: details }));
