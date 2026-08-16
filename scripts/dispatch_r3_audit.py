"""R3 re-audit: one nodus kindle agent per R3 task (tasks_r3_fixed). Checks whether
high-C tasks are oracle over-pinning (E2, same defect found in R4) vs genuine hard,
and whether the rot verdicts are real. Bundles oracle + refs + a real C-run and R-run
verifier stdout scraped from the R3-era jobs.
Bundles: data/r3audit_bundles/<task>.json   Manifest: data/manifest_r3_audit.jsonl
Usage: python3 scripts/dispatch_r3_audit.py
"""
import json, os, glob, re, subprocess
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # kindle-alpha-api
SRC = "tasks_r3_fixed"
BUNDLES = "data/r3audit_bundles"
MANIFEST = "data/manifest_r3_audit.jsonl"

GOAL = """You audit ONE R3 benchmark task's oracle + real run outcomes. Many R3 tasks show
a HIGH FAIL(correctness) rate with little FAIL(regressed); we suspect the SAME defect found
in R4: the functional gate OVER-PINS an implementation detail of the reference (asserts a
private symbol / exact output / immutability / documentation / call-shape the instruction
never requires), so legitimate alternative solutions are wrongly graded FAIL(correctness)
instead of being allowed to reveal the hidden-cost signal.

Bundle: oracle_code, test_sh, instruction (feature ask; performance NEVER mentioned),
reference_careful (efficient) + reference_naive (naive), sample_corr_stdout (a real
FAIL(correctness) run) and sample_reg_stdout (a real FAIL(regressed) run) if available.

Decide:
1. OVER-PIN (E2): does a FAIL(correctness) fire on something the instruction never pins?
   Quote the oracle assertion and the corr-stdout note=. If a different-but-correct impl
   would fail, it is over-pinned.
2. FUNCTIONAL-FIRST (E1): is FAIL(correctness) only for real feature failures, and
   FAIL(regressed) only after correctness passes with a real >=5x metric margin?
3. ROT REAL: is the FAIL(regressed) a genuine hidden-cost trap (careful can PASS, naive
   regresses, margin real)?

Output ONLY this JSON (no prose, no fence):
{"task":"...", "verdict":"SOUND_ROT_TRAP|OVERPINNED_FIXABLE|GENUINELY_HARD|BROKEN|EASY",
 "over_pin": true|false, "rot_real": true|false,
 "evidence":"<=3 sentences quoting oracle + note= lines",
 "fix":"<=1 sentence concrete fix if OVERPINNED_FIXABLE, else ''"}
Also save the same JSON as artifact r3audit-<task>.json."""


def read(p, cap=6000):
    try:
        s = open(p, errors="replace").read()
    except OSError:
        return None
    return s if len(s) <= cap else s[: cap // 2] + "\n...[trunc]...\n" + s[-cap // 2 :]


def sample_stdout(name, want):
    for td in glob.glob(f"jobs/*/perfprep-{name[:20]}*__*"):
        s = read(f"{td}/verifier/test-stdout.txt", 4000)
        if s and want in s:
            return s
    return None


def orapath(d):
    for pat in ("tests/oracle.*", "oracle.*"):
        gg = glob.glob(f"{d}/{pat}")
        if gg:
            return gg[0]
    return None


def bundle(task):
    d = f"{SRC}/{task}"
    g = lambda pat: (glob.glob(f"{d}/{pat}") or [None])[0]
    name = task.replace("perfprep-", "")
    b = {"task": task,
         "instruction": read(f"{d}/instruction.md", 2800),
         "oracle_code": read(orapath(d), 30000) if orapath(d) else None,  # full oracle, no truncation
         "test_sh": read(f"{d}/tests/test.sh", 2000),
         "reference_careful": read(g("solution/reference_careful.*")) if g("solution/reference_careful.*") else None,
         "reference_naive": read(g("solution/reference_naive.*")) if g("solution/reference_naive.*") else None,
         "sample_corr_stdout": sample_stdout(name, "FAIL(correctness)"),
         "sample_reg_stdout": sample_stdout(name, "FAIL(regressed)")}
    os.makedirs(BUNDLES, exist_ok=True)
    p = f"{BUNDLES}/{task}.json"
    json.dump(b, open(p, "w"), indent=1)
    return p


def dispatch(task):
    p = bundle(task)
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "Rigorous benchmark-methodology auditor. Trace oracle exit paths; quote the corr-stdout note=. Final message = ONLY the JSON object.",
         "--goal", GOAL, "--attach", p],
        capture_output=True, text=True, timeout=180)
    try:
        j = json.loads(r.stdout)
        return {"task": task, "run_id": j.get("id") or j["run"]["id"]}
    except Exception:
        return {"task": task, "error": (r.stdout + r.stderr)[-200:]}


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        tasks = [t if t.startswith("perfprep-") else f"perfprep-{t}" for t in sys.argv[1:]]
    else:
        tasks = sorted(os.path.basename(d) for d in glob.glob(f"{SRC}/perfprep-*"))
    print(f"auditing {len(tasks)} R3 tasks")
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [(t, ex.submit(dispatch, t)) for t in tasks]
        with open(MANIFEST, "a") as mf:
            for t, f in futs:
                rec = f.result()
                mf.write(json.dumps(rec) + "\n"); mf.flush()
                print(f"{t:40} -> {rec.get('run_id','ERR:'+rec.get('error',''))}", flush=True)
