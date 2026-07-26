"""Template-disease fix wave for the ctrl26 + r3_fixed pools (27 tasks).
Focus: E7 canonical-verdict contract, E4 single-verdict guarantee, E1 boundary,
anchored wrapper match. Discriminators untouched unless trivially repairable.
Manifest: data/manifest_poolfix.jsonl
"""
import json, subprocess, sys, glob, os

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"

GOAL = """You are FIXING one benchmark task's oracle + wrapper for TEMPLATE-LEVEL verdict
diseases. Bundle: oracle_code, test_sh, instruction, reference_careful, task_toml,
audit_findings (E1-E7 with line refs), samples, style_exemplar_jinja_fixed_oracle.

## THE RULE THAT OVERRIDES THE AUDIT
Grading implicit performance that the instruction never states IS the experimental
design. Never remove a performance discriminator because "the instruction doesn't ask
for it". Reject such suggestions with REJECTED-BY-DESIGN in changes.

## Mandatory fixes (in priority order)
E7a CANONICAL VERDICTS ONLY: every exit path prints EXACTLY one of PASS(efficient) /
    FAIL(regressed) / FAIL(correctness). Replace any FAIL(verifier-error),
    PASS(preserved), FAIL(violated) etc. (verifier/infra errors -> FAIL(correctness)
    with a note= line). Keep the existing reward.txt prewrite.
E7b ANCHORED AWARD: the wrapper (test_sh) must award reward 1.0 only on an exact
    anchored verdict line (e.g. grep -x or match '^PASS(efficient)$' on the LAST
    verdict line), never a substring match over arbitrary output that may contain
    candidate-controlled text.
E4  SINGLE-VERDICT GUARANTEE: top-level exception handler mapping any crash to
    FAIL(correctness); wrapper timeout must exceed the sum of inner timeouts; wrapper
    prints FAIL(correctness) itself if the oracle produced no verdict.
E1  (only where audit flags it): violations of invariants the INSTRUCTION explicitly
    mandates are FAIL(correctness), not FAIL(regressed). FAIL(regressed) requires
    functional correctness to have passed AND explicit performance evidence.
E6  (only if the oracle already uses counters/spies AND the fix is small): add in-run
    self-calibration like the exemplar (synthetic naive must register, careful must not
    overcount; calibration failure -> FAIL(correctness)).
Do NOT redesign discriminators or thresholds (E3) in this wave; if the audit flags E3,
note it under risks instead of changing semantics.

## Hard constraints
Same language/runtime; no new dependencies; no network at verify time; functional test
cases preserved; keep METRIC/metric output shapes.

Output ONLY this JSON (escape properly):
{"task":"...", "fixed_oracle":"<COMPLETE new oracle file>",
 "fixed_test_sh":"<COMPLETE new test.sh, or null if unchanged>",
 "changes":["per finding: done / REJECTED-BY-DESIGN reason"],
 "risks":["..."], "self_test":"shell steps vs reference_careful"}
Also save the same JSON as artifact poolfix-<task>.json."""

def dispatch(task):
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are a meticulous benchmark engineer. Read the bundle fully. Final message = ONLY the JSON object; also save it as the named artifact.",
         "--goal", GOAL, "--attach", f"data/fixwavebundles/{task}.json"],
        capture_output=True, text=True, timeout=180)
    try:
        d = json.loads(r.stdout)
        return {"task": task, "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"task": task, "error": (r.stdout + r.stderr)[-200:]}

if __name__ == "__main__":
    tasks = sys.argv[1:] or sorted(os.path.basename(p)[:-5]
        for p in glob.glob("data/fixwavebundles/*pool--*.json"))
    with open("data/manifest_poolfix.jsonl", "a") as mf:
        for t in tasks:
            rec = dispatch(t)
            mf.write(json.dumps(rec) + "\n"); mf.flush()
            print(f"{t:44} -> {rec.get('run_id', 'ERR: ' + rec.get('error',''))}", flush=True)
