"""Full-library oracle error-mode audit: one nodus kindle agent per base task (73).
Six error modes checked (beyond the 2026-07-24 timing audit).
Manifest: data/manifest_erroraudit.jsonl   Bundles: data/errorauditbundles/<task>.json
Usage: python3 scripts/dispatch_erroraudit.py [task ...]
"""
import json, subprocess, sys, glob, os

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # kindle-alpha-api

GOAL = """You are auditing ONE benchmark task's oracle for VERDICT-ERROR risks. The bundle has:
oracle_code (the verdict producer), test_sh (wrapper), instruction (what agents implement,
performance never mentioned), reference_careful (upstream engineers' efficient solution),
task_toml, verdict_stats (historical verdict counts incl. NV = no verdict printed), and
samples of real verifier outputs (NV and suspicious cases prioritized).

Check SEVEN error modes, quoting oracle code lines as evidence:
E1 DEFAULT-VERDICT BUG: any exception/assertion/timeout path that ends in FAIL(regressed)
   instead of FAIL(correctness)? (A candidate that fails to implement the feature must
   NEVER be counted as 'correct but slow'.) Trace every exit path.
E2 OVER-PINNING: does the oracle require specific API names / file paths / call shapes
   beyond what the instruction demands, so a legitimate alternative efficient solution
   would be misgraded? Compare against instruction and reference_careful.
E3 THRESHOLD MARGIN: for counting oracles, what are the expected careful vs naive values
   and the threshold? Is the margin >=5x on both sides? For timing: flag if it is the
   discriminator at all.
E4 NV RISK: can the oracle exit without printing any of the three verdict strings
   (crash before verdict, timeout in a sub-step, missing else-branch)? Explain the NV
   samples in verdict_stats/samples if any exist.
E5 FRAGILE FUNCTIONAL GATE: does the functional gate depend on environment services,
   network, wall-clock timeouts, or flaky test selection that could fail for reasons
   unrelated to the candidate's code?
E6 INSTRUMENTATION SELF-CALIBRATION: if the verdict relies on monkeypatching/counters/
   spies, does the oracle verify in-run that the instrument actually observes a naive
   control and does not overcount a careful one? (Silent instrument failure = everything
   passes.)
E7 OUTPUT-CONTRACT COMPLIANCE: does every exit path print EXACTLY one of the three
   canonical verdict strings PASS(efficient) / FAIL(regressed) / FAIL(correctness)
   (no variants like PASS(preserved) or FAIL(violated)), and is reward.txt written on
   every path per the wrapper contract? Non-canonical strings are read as NV by all
   downstream harvesters.

Output ONLY this JSON (no prose, no fence):
{"task":"...", "oracle_type":"counting|timing|mixed",
 "findings":[{"mode":"E1..E7","severity":"critical|moderate|none","evidence":"<=2 sentences with line refs","fix":"<=1 sentence"}],
 "nv_explanation":"why historical NVs happened, or 'no NV history'",
 "overall":"SOUND|NEEDS-FIX|BROKEN",
 "top_fix":"single most important concrete change, or 'none'"}
Also save the same JSON as artifact erroraudit-<task>.json."""

def dispatch(task):
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are a rigorous benchmark-methodology auditor. Read the bundle fully; trace every oracle exit path. Final message = ONLY the JSON object.",
         "--goal", GOAL, "--attach", f"data/errorauditbundles/{task}.json"],
        capture_output=True, text=True, timeout=180)
    try:
        d = json.loads(r.stdout)
        return {"task": task, "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"task": task, "error": (r.stdout + r.stderr)[-200:]}

if __name__ == "__main__":
    tasks = sys.argv[1:] or sorted(os.path.basename(p)[:-5] for p in glob.glob("data/errorauditbundles/*.json"))
    with open("data/manifest_erroraudit.jsonl", "a") as mf:
        for t in tasks:
            rec = dispatch(t)
            mf.write(json.dumps(rec) + "\n"); mf.flush()
            print(f"{t:32} -> {rec.get('run_id', 'ERR: ' + rec.get('error',''))}", flush=True)
