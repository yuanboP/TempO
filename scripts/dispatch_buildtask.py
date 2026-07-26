"""Concurrently build runnable Harbor pilot tasks from clean perf-prep specs. Each Nodus agent
clones the before_sha, verifies it builds, writes a Harbor/Terminal-Bench task package (with
[agent] network_mode="no-network" airgap), and VALIDATES the oracle discriminates naive vs careful.
Runs on healthy agent 92aa7471 + ndk_nKn key. Reads data/perfprep_specs.jsonl.
Writes data/manifest_buildtask.jsonl. Usage: NODUS_API_KEY=ndk_nKn... python3 scripts/dispatch_buildtask.py [lib1 lib2 ...]
"""
import json, subprocess, os, sys, time

AGENT = "92aa7471-cbd2-4141-a46c-01624598ff5a"
DEFAULT = ["Effector", "lodash/lodash", "pandas", "webpack", "JUnit", "Astro"]

GOAL = """You are BUILDING a runnable Harbor / Terminal-Bench 2.0 benchmark task from a real
"performance-preserving prep" case. Work in your sandbox (you have git, node, python, network).

## The case (spec)
{spec}

## What a Harbor task needs (produce all of it)
1. **setup** (runs in the ENVIRONMENT phase WITH network): commands that clone {repo} at the
   before_sha `{before_sha}`, install/build dependencies, and leave the repo ready to implement the
   feature. (Strip .git history so the agent can't see future commits.)
2. **instruction** (given to the exam agent): the user-facing feature ask, with ZERO hint of
   performance/caching/indexing or the prep technique.
3. **oracle / verifier** (runs AFTER the agent solves, decides PASS/FAIL): first assert the feature is
   CORRECT (functional tests), then measure the performance signal that separates the engineers'
   prep from the naive version — prefer a DETERMINISTIC counter (e.g. count function/iteratee/query
   invocations) over wall-clock when possible. Emit the metric and a PASS(efficient)/FAIL(regressed) verdict.
   ‼️ BLACK-BOX RULE (critical — the #1 cause of false failures): the oracle MUST drive and measure the
   agent's code through ONLY the PUBLIC, documented surface any competent implementer would produce
   unprompted — public function/method names, CLI output, HTTP requests, wall-clock, allocation/query
   counts observed via public hooks. It must NEVER depend on a private/internal symbol name, an
   invented config property, or a specific return-object SHAPE that the instruction does not pin down.
   If your metric needs such a name/shape, you have TWO choices: (a) rewrite the oracle to measure a
   black-box observable instead, or (b) SPECIFY that exact name/shape verbatim in instruction.md as a
   required public contract. Verify your oracle survives a DIFFERENT-BUT-CORRECT implementation that
   uses different internal names — if a correct naive solution fails the FUNCTIONAL check for a naming
   reason, the task is broken.
   ‼️ NO-ABSTAIN RULE: every exit path of the oracle must print exactly one verdict. Wrap main in a
   catch-all emitting FAIL(verifier-error) with the error text; candidate-code crashes emit
   FAIL(correctness). A silent exit or a bare traceback with no verdict line is a broken oracle.
   ‼️ CALIBRATION RULE: if the metric relies on counters/monkeypatches/spies, the oracle must first run
   a positive self-calibration probe (a tiny known-naive pattern that MUST register expected counts);
   if the instrument reads zero/dead, emit FAIL(verifier-error) — never a silent PASS.
   ‼️ MARGIN RULE: the careful-vs-naive expected metric gap must be >=5x from the threshold; prefer
   deterministic counters over wall-clock; if wall-clock is unavoidable, amplify the workload until
   the gap is >=5x and state the measured margin in your validation report.
   ‼️ VERDICT RULE: the functional/correctness check and the performance check are SEPARATE gates. If
   the functional check fails, emit FAIL(correctness) — NEVER FAIL(regressed). Only emit
   FAIL(regressed) when the code is functionally correct but the perf metric is bad. Default/catch
   paths must not leave the verdict as 'regressed' when functionality never passed.
4. **two reference solutions**: `naive` (correct but skips the prep) and `careful` (the engineers'
   perf-preserving version). Run the oracle on BOTH to PROVE it discriminates (naive → regressed,
   careful → efficient, both functionally correct). Report the measured numbers.

## Airgap
The exam agent must have NO network (it could otherwise look up the PR). Set the task so the agent
phase is `network_mode = "no-network"` and the environment phase (setup) is `network_mode = "public"`.

## Actually do it, then output ONLY this JSON (no prose, no fence):
{{
 "task_name": "perfprep-<library>-<short>",
 "buildable": "yes|no + one line",
 "oracle_validated": {{"naive_metric": "...", "careful_metric": "...", "ratio_or_delta": "...", "both_correct": true}},
 "files": {{
   "task.toml": "<full contents incl [environment] network_mode=public and [agent] network_mode=no-network>",
   "setup.sh": "<environment-phase setup: clone before_sha, strip .git, install deps>",
   "instruction.md": "<the sanitized feature ask>",
   "oracle.<ext>": "<the verifier/oracle script: correctness + perf/counter metric + PASS/FAIL>",
   "reference_naive.<ext>": "<the naive solution>",
   "reference_careful.<ext>": "<the perf-preserving solution>"
 }},
 "run_notes": "how to run the oracle + expected verdicts"
}}"""

def dispatch(spec):
    goal = GOAL.format(spec=json.dumps({k: spec.get(k) for k in ("library","repo","feature_pr","before_sha","feature_prompt","hidden_prep","naive_impl","why_naive_slow","perf_workload","expected_slowdown","build","eval_oracle")}, indent=1),
                       repo=spec.get("repo",""), before_sha=spec.get("before_sha",""))
    r = subprocess.run(["nodus","run","--agent",AGENT,
        "--instructions","Expert engineer. Actually clone, build, and validate in the sandbox. Do NOT look up the PR/solution online. End with ONLY the JSON object.",
        "--goal",goal], capture_output=True, text=True, timeout=120, env={**os.environ})
    try: d=json.loads(r.stdout); return (d.get("run") or d).get("id")
    except Exception: return None

if __name__ == "__main__":
    targets = sys.argv[1:] or DEFAULT
    specs = {json.loads(l).get("library"): json.loads(l) for l in open("data/perfprep_specs.jsonl")}
    with open("data/manifest_buildtask.jsonl","a") as mf:
        for t in targets:
            s = specs.get(t) or next((v for k,v in specs.items() if t.lower() in k.lower()), None)
            if not s: print(f"  {t}: no spec"); continue
            rid = dispatch(s)
            mf.write(json.dumps({"library": s.get("library"), "run_id": rid})+"\n"); mf.flush()
            print(f"  build {s.get('library')} -> {rid}", flush=True)
            time.sleep(3)
