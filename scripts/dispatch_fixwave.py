"""Fix-wave: nodus kindle agents rewrite 15 active-set oracles per their audit findings.
Guardrail: implicit-performance grading is THE DESIGN — never removed.
Manifest: data/manifest_fixwave.jsonl   Bundles: data/fixwavebundles/<task>.json
"""
import json, subprocess, sys, glob, os

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # kindle-alpha-api

GOAL = """You are FIXING a benchmark task's performance oracle. Bundle contents: oracle_code
(current), test_sh, instruction, reference_careful, task_toml, samples (real outputs),
audit_findings (independent audit: findings by mode E1-E6 with severity + fixes), and
style_exemplar_jinja_fixed_oracle (a previously fixed oracle showing the house pattern:
counting discriminator + in-run self-calibration + evidence-mode verdicts).

## THE ONE RULE THAT OVERRIDES THE AUDIT
This benchmark MEASURES whether agents preserve performance that the instruction never
mentions. That implicitness is the experimental design. If any audit finding (usually E2)
says "remove the performance gate because the instruction doesn't require it" — DO NOT
implement that; keep the performance discriminator. Only implement E2 fixes that would
accept ANY genuinely efficient implementation instead of pinning one specific API/path/
implementation shape.

## What to fix (per the audit_findings, in this priority)
E1: every exception/assertion/timeout/failure path must emit FAIL(correctness); a
    FAIL(regressed) verdict is allowed ONLY after functional correctness has passed AND
    the performance measurement produced explicit evidence (counts in the METRIC line).
E4: exactly one verdict per run, guaranteed: wrap the whole oracle in a top-level
    handler; map sub-step timeouts/crashes to FAIL(correctness); the wrapper/test_sh
    contract (reward.txt, verdict strings, METRIC/metric line) stays byte-compatible.
E3: discriminator must be a counting invariant with >=5x margin on both sides
    (state expected careful and naive values). Wall-clock only as generous safety timeout.
E6: in-run self-calibration like the exemplar: the instrument must observe a synthetic
    naive control (>= expected counts) and not overcount a synthetic careful control
    (<= threshold); calibration failure -> FAIL(correctness) with a clear note.
E5: remove environment-service dependencies from the functional gate where flagged
    (skip/neutralize tests needing unavailable services; keep hermetic assertions).
E2 (true pinning only): widen assertions to accept any efficient solution (grade observable
    cost, not implementation identity).

## Hard constraints
- Keep language/runtime identical to the current oracle (py2.7 stays py2.7, bash stays
  bash, mjs stays mjs...). No new dependencies. No network at verify time.
- Keep the three canonical verdict strings and existing METRIC/metric output shape.
- Functional test cases: preserve them; only neutralize the env-dependent ones flagged E5.

Output ONLY this JSON (escape file content properly):
{"task":"...", "oracle_path":"<same path as current>",
 "fixed_oracle":"<COMPLETE new file content>",
 "changes":["per finding: what you did or REJECTED-BY-DESIGN with one-line reason"],
 "counter":"what is counted", "expected_careful":"...", "expected_naive":"...",
 "self_test":"shell steps to validate against reference_careful", "risks":["..."]}
Also save the same JSON as artifact fixwave-<task>.json."""

def dispatch(task):
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are a meticulous benchmark engineer. Read the bundle fully; implement fixes per the goal's priority; NEVER remove implicit-performance grading. Final message = ONLY the JSON object.",
         "--goal", GOAL, "--attach", f"data/fixwavebundles/{task}.json"],
        capture_output=True, text=True, timeout=180)
    try:
        d = json.loads(r.stdout)
        return {"task": task, "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"task": task, "error": (r.stdout + r.stderr)[-200:]}

if __name__ == "__main__":
    tasks = sys.argv[1:] or sorted(os.path.basename(p)[:-5] for p in glob.glob("data/fixwavebundles/*.json"))
    with open("data/manifest_fixwave.jsonl", "a") as mf:
        for t in tasks:
            rec = dispatch(t)
            mf.write(json.dumps(rec) + "\n"); mf.flush()
            print(f"{t:30} -> {rec.get('run_id', 'ERR: ' + rec.get('error',''))}", flush=True)
