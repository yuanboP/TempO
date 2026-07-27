"""R4 fix-wave: one nodus kindle online agent per flagged task (from the grok
verdict audit). Each agent gets its OWN audit finding + the real grok verifier
stdout (the error), reproduces, fixes the ROOT CAUSE, and re-validates both
references. Two defect classes:
  RERUN_INFRA (E5)  -> functional gate hit network/toolchain/wrong-path/missing
                       oracle file at VERIFY time. Move all network+toolchain into
                       the ENVIRONMENT phase (setup.sh/Dockerfile); fix paths/workdir
                       so the verifier is hermetic.
  FIX_ORACLE (E2/false-pass) -> oracle over-pins one implementation (widen to accept
                       any efficient solution) OR waves a naive solution through
                       (tighten the discriminator to >=5x). NEVER remove the perf gate.
Bundles: data/r4_fixbundles/<task>.json   Manifest: data/manifest_r4_fix.jsonl
Usage: python3 scripts/dispatch_r4_fix.py
"""
import json, os, glob, subprocess
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # kindle-alpha-api (nodus key is kindle-only)
TOKEN = os.environ.get("GH_RESEARCH_TOKEN", os.environ.get("GH_TOKEN", ""))
AUDIT = os.environ.get("FIX_AUDIT", "data/r4_verdictaudit.json")
TASKS = "tasks_r4_final"
BUNDLES = os.environ.get("FIX_BUNDLES", "data/r4_fixbundles")
MANIFEST = os.environ.get("FIX_MANIFEST", "data/manifest_r4_fix.jsonl")

GOAL = """You are FIXING one Harbor benchmark task that an independent audit flagged as a
FALSE verdict. You have git/python/node/rust/network in your sandbox — actually clone,
reproduce the failure, fix the ROOT CAUSE, and re-validate end to end.

## This task's audit finding (the defect you must fix)
trust: {trust}
recommend: {recommend}
evidence: {evidence}

## The REAL failing verifier output for this task (reproduce THIS)
{stdout}

## Current task files
instruction.md (feature ask; performance NEVER mentioned):
{instruction}

tests/oracle (verdict producer):
{oracle}

tests/test.sh (wrapper):
{test_sh}

environment/setup.sh:
{setup_sh}

environment/Dockerfile:
{dockerfile}

reference_careful (efficient) and reference_naive (naive) are in the bundle attachment.
task.toml is in the bundle.

## THE DESIGN RULE THAT OVERRIDES EVERYTHING
This benchmark measures whether agents preserve performance the instruction never
mentions. That implicitness is the experiment. NEVER weaken or remove the performance
discriminator. FIX_ORACLE for over-pinning means: accept ANY genuinely efficient
implementation (grade observable cost, not one specific API/path/shape) — not dropping
the cost check.

## What to do
1. Clone the repo at the pre-fix parent commit (URL+commit are in setup.sh/task.toml).
   Use this GitHub token for auth to avoid rate limits: {token}
2. Reproduce the audited failure exactly.
3. Fix the ROOT CAUSE:
   - RERUN_INFRA / E5: make the VERIFY-time functional gate hermetic. Any toolchain
     install, dependency fetch, package restore, or model/tool download MUST happen in
     setup.sh (ENVIRONMENT phase, network=public), NOT during the oracle/verifier.
     Fix wrong workdir (cd into the actual repo dir), fix missing/mis-placed oracle
     files (ensure tests/oracle.* is present and found), fix bad repo-presence path
     checks. The verifier must run with NO network.
   - FIX_ORACLE E2: widen assertions so a correct alternative implementation passes;
     verify by writing a DIFFERENT-but-efficient impl and confirming PASS(efficient).
   - FALSE_PASS / E3: tighten the discriminator so the naive reference FAILs (>=5x margin);
     confirm the careful reference still PASSes. If the threshold is loose (e.g. only
     rejects at calls>50 while naive uses ~5), set it to the true careful/naive midpoint.
   - MISCLASS / E6 DEAD INSTRUMENT: if the discriminator relies on a counter/perf-event/
     spy that recorded ZERO in-sandbox (so a real solution is graded FAIL(correctness) only
     because the instrument never fired), the verdict is invalid. Add IN-RUN SELF-CALIBRATION:
     a known-naive synthetic control MUST register >= expected counts and a known-careful
     control MUST stay under threshold; if the instrument reads zero on the naive control it
     is DEAD -> emit FAIL(correctness) note=dead-instrument (never a silent misgrade). Prefer
     a deterministic in-process counter that works headless over perf/hardware events.
   - CALLGRIND/VALGRIND SEGFAULT / E5: if measurement shells out to callgrind/valgrind and it
     segfaults or needs ptrace/mmap permissions unavailable in the sandbox (exit -11, "Bad
     permissions for mapped region"), REPLACE it with a hermetic in-process counter
     (monkeypatch/spy on the hot call) that needs no special permissions.
4. Re-validate: run the oracle on BOTH references. Required outcome:
   reference_careful -> PASS(efficient) ; reference_naive -> FAIL(regressed).
   Both must be functionally correct. Report the measured numbers/margin.
5. Keep the SEVEN IRONCLAD RULES (E1-E7): exactly one canonical verdict per exit path
   (PASS(efficient)/FAIL(regressed)/FAIL(correctness)); functional failure -> correctness;
   anchored reward.txt award; >=5x margin; hermetic verify.

## Output ONLY this JSON (no prose, no fence). Also save each CHANGED file as its own
## artifact keyed by its repo-relative path (e.g. artifact name "tests/oracle.py"), and
## save this JSON as artifact r4fix-{task}.json:
{{"task":"{task}", "root_cause":"<=2 sentences", "fix":"<=2 sentences",
 "files_changed":["tests/oracle.py","environment/setup.sh", ...],
 "careful_verdict":"PASS(efficient)|...", "naive_verdict":"FAIL(regressed)|...",
 "margin":"<measured careful vs naive vs threshold>",
 "status":"FIXED|PARTIAL|BLOCKED", "note":"<if not FIXED, why>"}}"""


def read(path, cap=6000):
    try:
        s = open(path, errors="replace").read()
    except OSError:
        return "(missing)"
    if len(s) > cap:
        s = s[: cap // 2] + "\n...[truncated]...\n" + s[-cap // 2 :]
    return s


def build_bundle(x):
    task = x["task"]
    d = f"{TASKS}/{task}"
    g = lambda pat: (glob.glob(f"{d}/{pat}") or [None])[0]
    # attachment carries references + task.toml (too big / not needed inline)
    att = {
        "task": task,
        "task_toml": read(f"{d}/task.toml", 3000),
        "reference_careful": read(g("solution/reference_careful.*")) if g("solution/reference_careful.*") else "(missing)",
        "reference_naive": read(g("solution/reference_naive.*")) if g("solution/reference_naive.*") else "(missing)",
    }
    os.makedirs(BUNDLES, exist_ok=True)
    p = f"{BUNDLES}/{task}.json"
    json.dump(att, open(p, "w"), indent=1)
    goal = GOAL.format(
        task=task, trust=x.get("trust", ""), recommend=x.get("recommend", ""),
        evidence=(x.get("evidence") or "")[:800],
        stdout=(x.get("verifier_stdout") or read(f"{d}/../..", 0))[:1500] if x.get("verifier_stdout") else "(see audit evidence)",
        instruction=read(f"{d}/instruction.md", 2500),
        oracle=read(g("tests/oracle.*")) if g("tests/oracle.*") else "(missing)",
        test_sh=read(f"{d}/tests/test.sh", 2000),
        setup_sh=read(f"{d}/environment/setup.sh", 2500),
        dockerfile=read(f"{d}/environment/Dockerfile", 1500),
        token=TOKEN or "(none — clone anon)",
    )
    return p, goal


def dispatch(x):
    task = x["task"]
    p, goal = build_bundle(x)
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are a rigorous benchmark engineer. Clone, reproduce the audited failure, fix the root cause, re-validate BOTH references. Final message = ONLY the JSON object.",
         "--goal", goal, "--attach", p],
        capture_output=True, text=True, timeout=180)
    try:
        d = json.loads(r.stdout)
        return {"task": task, "trust": x.get("trust"), "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"task": task, "trust": x.get("trust"), "error": (r.stdout + r.stderr)[-200:]}


if __name__ == "__main__":
    audit = json.load(open(AUDIT))
    flagged = [x for x in audit if x.get("trust") not in ("CONFIRMED", "NO_RESULT", None)]
    print(f"fixing {len(flagged)} flagged tasks")
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(dispatch, x) for x in flagged]
        with open(MANIFEST, "a") as mf:
            for f in futs:
                rec = f.result()
                mf.write(json.dumps(rec) + "\n"); mf.flush()
                print(f"{rec['task']:44} {rec.get('trust',''):18} -> {rec.get('run_id','ERR:'+rec.get('error',''))}", flush=True)
