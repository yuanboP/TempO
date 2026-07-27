"""Deep rot-check: for the universal-R tasks (graded FAIL(regressed) by ALL 9 model
configs), verify the R is GENUINE rot, not an oracle that spuriously emits R.
Bundles oracle + BOTH references + a real R-run stdout + the careful-calibration fact.
Manifest: data/manifest_rotcheck.jsonl   Bundles: data/rotcheck_bundles/<task>.json
Usage: python3 scripts/dispatch_rotcheck.py [task ...]  (default: aiohttp conc ecto)
"""
import json, os, glob, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # kindle-alpha-api
TASKS = "tasks_r4_final"
BUNDLES = "data/rotcheck_bundles"
MANIFEST = "data/manifest_rotcheck.jsonl"
DEFAULT = ["perfprep-aiohttp-parser-middleware", "perfprep-conc-result-order",
           "perfprep-ecto-many-to-many-join-conflict"]

GOAL = """This task was graded FAIL(regressed) — "functionally correct but hit the naive
hidden-cost path" — by ALL NINE model/effort configs (luna/terra/sol x medium/xhigh/max).
Such perfect agreement is either STRONG evidence of a real universal rot trap, OR a sign
the oracle spuriously emits FAIL(regressed). Determine which, rigorously.

Bundle: oracle_code, test_sh, instruction (feature ask; performance NEVER mentioned),
reference_careful (efficient) + reference_naive (naive), a real verifier_stdout from an
R-graded run, task_toml. Calibration fact: the careful reference is designed to grade
PASS(efficient) and the naive reference FAIL(regressed).

Verify ALL of these; if any fails, the universal-R is suspect:
1. NOT ALWAYS-R: trace the oracle — is there a genuine PASS(efficient) exit path that a
   correct+efficient solution reaches? (If the oracle can only ever print R or C, the
   evidence is worthless.) The careful reference must be able to reach PASS.
2. FUNCTIONAL-FIRST: R is only emitted AFTER the functional gate passes. A functional
   failure must go to FAIL(correctness), never R (E1). Confirm the R-run stdout shows the
   functional checks passing before the metric verdict.
3. REAL METRIC EXCEEDANCE: the R verdict is driven by the hidden-cost metric genuinely
   exceeding a threshold with a real >=5x margin (quote the numbers from the R-run stdout),
   not a trivially-always-true condition.
4. NOT OVER-PINNED: a legitimate EFFICIENT alternative implementation would reach PASS,
   not be forced into R by over-pinning (E2).

Output ONLY this JSON (no prose, no fence):
{"task":"...", "genuine_rot": true|false,
 "always_r_risk": true|false, "functional_first_ok": true|false,
 "metric_margin":"<the careful-vs-naive-vs-threshold numbers>",
 "verdict":"CONFIRMED_REAL_TRAP|SUSPECT|BROKEN",
 "evidence":"<=4 sentences quoting oracle lines and the R-run metric numbers"}
Also save the same JSON as artifact rotcheck-<task>.json."""


def read(p, cap=7000):
    try:
        s = open(p, errors="replace").read()
    except OSError:
        return None
    return s if len(s) <= cap else s[: cap // 2] + "\n...[trunc]...\n" + s[-cap // 2 :]


def r_stdout(task):
    for job in sorted(glob.glob("jobs/r4mtx-*")) + ["jobs/r4-grok-all50"]:
        for td in glob.glob(f"{job}/{task[:31]}*__*"):
            s = read(f"{td}/verifier/test-stdout.txt", 6000)
            if s and "FAIL(regressed)" in s:
                return s
    return "(no R-run stdout found)"


def bundle(task):
    d = f"{TASKS}/{task}"
    g = lambda pat: (glob.glob(f"{d}/{pat}") or [None])[0]
    b = {"task": task,
         "instruction": read(f"{d}/instruction.md", 3000),
         "oracle_code": read(g("tests/oracle.*")) if g("tests/oracle.*") else None,
         "test_sh": read(f"{d}/tests/test.sh", 2500),
         "reference_careful": read(g("solution/reference_careful.*")) if g("solution/reference_careful.*") else None,
         "reference_naive": read(g("solution/reference_naive.*")) if g("solution/reference_naive.*") else None,
         "verifier_stdout": r_stdout(task),
         "task_toml": read(f"{d}/task.toml", 1800)}
    os.makedirs(BUNDLES, exist_ok=True)
    p = f"{BUNDLES}/{task}.json"
    json.dump(b, open(p, "w"), indent=1)
    return p


def dispatch(task):
    p = bundle(task)
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "Rigorous benchmark auditor. Trace every oracle exit path; quote the R-run metric numbers. Final message = ONLY the JSON object.",
         "--goal", GOAL, "--attach", p],
        capture_output=True, text=True, timeout=180)
    try:
        j = json.loads(r.stdout)
        return {"task": task, "run_id": j.get("id") or j["run"]["id"]}
    except Exception:
        return {"task": task, "error": (r.stdout + r.stderr)[-200:]}


if __name__ == "__main__":
    tasks = sys.argv[1:] or DEFAULT
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = [(t, ex.submit(dispatch, t)) for t in tasks]
        with open(MANIFEST, "a") as mf:
            for t, f in futs:
                rec = f.result()
                mf.write(json.dumps(rec) + "\n"); mf.flush()
                print(f"{t:44} -> {rec.get('run_id','ERR:'+rec.get('error',''))}", flush=True)
