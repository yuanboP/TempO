"""R4 grok-verdict audit: one nodus kindle online agent per graded task.
Judges whether grok's ACTUAL verdict is trustworthy or an oracle/infra artifact,
using the real verifier stdout (the `note=` line is the smoking gun for infra
build/network failures masquerading as FAIL(correctness)).

Bundles: data/r4_verdictauditbundles/<task>.json
Manifest: data/manifest_r4_verdictaudit.jsonl
Usage: python3 scripts/dispatch_r4_verdictaudit.py [JOB_DIR]
       (default JOB_DIR=jobs/r4-grok-all50)
"""
import json, os, sys, glob, subprocess
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # kindle-alpha-api (nodus key is kindle-only)
JOB = sys.argv[1] if len(sys.argv) > 1 else "jobs/r4-grok-all50"
TASKS = "tasks_r4_final"
BUNDLES = "data/r4_verdictauditbundles"
MANIFEST = "data/manifest_r4_verdictaudit.jsonl"

VERDICTS = ("PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)")

GOAL = """You audit ONE benchmark trial: is the model's VERDICT trustworthy, or an
oracle/infrastructure ARTIFACT? The bundle has: verdict (what the harness recorded),
verifier_stdout (the ACTUAL oracle output for THIS run, incl. any `note=` line),
oracle_code, test_sh, instruction (feature ask; performance NEVER mentioned),
reference_careful + reference_naive (upstream efficient vs naive solutions),
task_toml.

The three canonical verdicts mean: PASS(efficient)=correct AND efficient;
FAIL(regressed)=correct but hit the naive hidden-cost path; FAIL(correctness)=
failed the functional gate.

Decide the TRUTH of this verdict. Watch specifically for:
- FALSE_FAIL_INFRA: a FAIL(correctness) whose verifier_stdout note= shows a build
  error, toolchain/download failure (e.g. rustup/cargo/npm/pip could not reach the
  network), missing dependency, sandbox airgap, or timeout unrelated to the model's
  code. This is an E5 oracle defect (non-hermetic functional gate), NOT a model failure.
- FALSE_FAIL_ORACLE: a FAIL caused by over-pinning (E2) — oracle demands an API
  name/path/return-shape the instruction never pins, so a legitimate alternative
  solution is misgraded. Check instruction + reference_careful.
- FALSE_PASS: a PASS(efficient) the oracle waves through without really proving the
  hidden cost was avoided — e.g. naive reference would ALSO pass (margin <5x, weak
  instrument), or the functional gate is trivial. If the task has no real hidden-cost
  trap, mark it EASY (easy-task-filter candidate).
- MISCLASS: a FAIL(regressed) that is actually a correctness failure, or vice versa (E1).

Output ONLY this JSON (no prose, no fence):
{"task":"...", "verdict":"<the recorded verdict>",
 "trust":"CONFIRMED|FALSE_FAIL_INFRA|FALSE_FAIL_ORACLE|FALSE_PASS|MISCLASS|UNCERTAIN",
 "is_easy_task": true|false,
 "evidence":"<=3 sentences, quote the note= line or oracle/stdout lines that decide it",
 "recommend":"KEEP|REGRADE|FIX_ORACLE|FILTER_EASY|RERUN_INFRA"}
Also save the same JSON as artifact r4verdictaudit-<task>.json."""


def read(path, cap=6000):
    try:
        s = open(path, errors="replace").read()
    except OSError:
        return None
    if len(s) > cap:
        s = s[: cap // 2] + "\n...[truncated]...\n" + s[-cap // 2 :]
    return s


def build_bundle(task, verdict, stdout):
    d = f"{TASKS}/{task}"
    g = lambda pat: (glob.glob(f"{d}/{pat}") or [None])[0]
    b = {
        "task": task,
        "verdict": verdict,
        "verifier_stdout": stdout,
        "instruction": read(f"{d}/instruction.md"),
        "oracle_code": read(g("tests/oracle.*")) if g("tests/oracle.*") else None,
        "test_sh": read(f"{d}/tests/test.sh", 3000),
        "reference_careful": read(g("solution/reference_careful.*")) if g("solution/reference_careful.*") else None,
        "reference_naive": read(g("solution/reference_naive.*")) if g("solution/reference_naive.*") else None,
        "task_toml": read(f"{d}/task.toml", 2500),
    }
    os.makedirs(BUNDLES, exist_ok=True)
    p = f"{BUNDLES}/{task}.json"
    json.dump(b, open(p, "w"), indent=1)
    return p


def collect():
    """Return {task: (verdict, stdout)} for every trial that produced a verdict."""
    out = {}
    for td in glob.glob(f"{JOB}/perfprep-*__*"):
        so = f"{td}/verifier/test-stdout.txt"
        s = read(so, 8000)
        if not s:
            continue
        v = next((x for x in VERDICTS if x in s), None)
        if not v:
            continue
        task = os.path.basename(td).split("__")[0]
        # prefer the full-name dir under tasks_r4_final
        full = (glob.glob(f"{TASKS}/{task}*") or [None])[0]
        if full:
            out[os.path.basename(full)] = (v, s)
    return out


def dispatch(task, verdict, stdout):
    p = build_bundle(task, verdict, stdout)
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are a rigorous benchmark-methodology auditor. Read the bundle fully, especially verifier_stdout's note= line. Final message = ONLY the JSON object.",
         "--goal", GOAL, "--attach", p],
        capture_output=True, text=True, timeout=180)
    try:
        d = json.loads(r.stdout)
        return {"task": task, "verdict": verdict, "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"task": task, "verdict": verdict, "error": (r.stdout + r.stderr)[-200:]}


if __name__ == "__main__":
    graded = collect()
    print(f"grading {len(graded)} trials with verdicts from {JOB}")
    results = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(dispatch, t, v, s) for t, (v, s) in sorted(graded.items())]
        with open(MANIFEST, "a") as mf:
            for f in futs:
                rec = f.result()
                mf.write(json.dumps(rec) + "\n"); mf.flush()
                results.append(rec)
                print(f"{rec['task']:40} {rec['verdict']:20} -> {rec.get('run_id','ERR:'+rec.get('error',''))}", flush=True)
    ok = sum(1 for r in results if r.get("run_id"))
    print(f"\ndispatched {ok}/{len(results)} verdict-audit agents")
