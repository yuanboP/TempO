"""Dispatch nodus kindle agents to REWRITE two broken oracles (jinja, react-suspense).
Output = complete fixed oracle file + rationale, for local review before adoption.
Manifest: data/manifest_oraclefix2.jsonl
"""
import json, subprocess, sys

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # kindle-alpha-api

GOAL = """You are FIXING a benchmark task's performance oracle. The attached bundle contains:
oracle_path, oracle_code (current, broken), test_sh, instruction (what agents implement),
reference_careful (the efficient upstream solution), environment Dockerfile/setup, an
independent AUDIT that diagnosed the problem and prescribed a fix direction, and 10 real
sample outputs.

Rewrite the oracle following the audit's fix, with these HARD requirements:
1. DETERMINISTIC verdicts: the regressed-vs-efficient discriminator must be a COUNTING
   invariant (call counts / render counts / instrumented operations), never wall-clock.
   Wall time may remain only as a generous safety timeout.
2. IDENTICAL output contract: print the same verdict strings PASS(efficient) /
   FAIL(regressed) / FAIL(correctness), a METRIC/JSON line with the measured numbers, and
   write reward.txt exactly as the current oracle does (keep test_sh compatible — same
   file name, same invocation).
3. FUNCTIONAL GATE UNCHANGED: keep the existing functional/correctness checks as-is
   (only restructure if they are the reason trials never complete, per the audit).
4. CALIBRATION BUILT-IN: choose thresholds so the careful reference passes with >=5x
   margin and a naive implementation fails by >=5x. State the expected careful and naive
   values for your counter in the rationale.
5. NO NETWORK at verify time; no new pip/npm dependencies (monkeypatch/instrument only
   what the environment already has).
6. Keep the file self-contained and executable in the same environment (see Dockerfile).

Output ONLY this JSON (no prose, no fence). Escape the file content properly:
{"task":"...", "oracle_path":"...", "fixed_oracle":"<COMPLETE new file content>",
 "changes":["..."], "counter":"what is counted and how",
 "expected_careful":"value/range", "expected_naive":"value/range",
 "risks":["..."], "self_test":"one shell command sequence to validate against the careful reference"}
Also save the same JSON as artifact oraclefix-<task>.json."""

def dispatch(task):
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are a meticulous benchmark engineer. Read the bundle fully, then write the complete fixed oracle. Final message = ONLY the JSON object.",
         "--goal", GOAL, "--attach", f"data/oraclebundles/fix-{task}.json"],
        capture_output=True, text=True, timeout=180)
    try:
        d = json.loads(r.stdout)
        return {"task": task, "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"task": task, "error": (r.stdout + r.stderr)[-200:]}

if __name__ == "__main__":
    tasks = sys.argv[1:] or ["jinja-title-brackets", "react-suspense-siblings"]
    with open("data/manifest_oraclefix2.jsonl", "a") as mf:
        for t in tasks:
            rec = dispatch(t)
            mf.write(json.dumps(rec) + "\n"); mf.flush()
            print(f"{t:28} -> {rec.get('run_id', 'ERR: ' + rec.get('error',''))}", flush=True)
