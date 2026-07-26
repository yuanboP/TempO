"""Oracle-noise audit: one nodus kindle agent per timing-based task.
Attaches data/oraclebundles/<task>.json (oracle code + instruction + careful ref +
verdict samples across all trials). Manifest: data/manifest_oracleaudit.jsonl.
"""
import json, subprocess, sys, glob, os

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # kindle-alpha-api

GOAL = """You are auditing the VERDICT RELIABILITY of one benchmark task's performance oracle.
Context: the benchmark gives an agent a feature request (performance never mentioned); a
deterministic oracle must classify the solution PASS(efficient) / FAIL(regressed) /
FAIL(correctness). Counting-based oracles (call counts, allocation counts) are robust.
TIMING-based oracles run inside containers (Modal) where wall-clock noise and machine
variance are real. We found one task (jinja) where run-to-run control drift (2.08x)
exceeds the careful-vs-naive separation (1.22x), making verdicts coin-flips near the line.

The attached JSON bundle has: oracle_code, test_sh, instruction, reference_careful, and
up to 25 samples of real verifier outputs (with verdicts) from actual trials.

Answer these, quoting oracle code lines:
1. DISCRIMINATOR: What quantity decides regressed-vs-efficient? Timing only, counting
   only, or mixed? Where does the threshold come from (hardcoded constant / in-run
   control run / relative ratio)?
2. MARGIN: From the samples, what is the actual separation between careful-like and
   naive-like measurements? What is the observed cross-run variance of the same quantity?
   Compute rough numbers from the samples' stdout_tail JSON blobs.
3. FLIP RISK: Are there samples close to the threshold where noise could flip the
   verdict? List any suspicious verdicts (e.g., near-threshold REG or PASS).
4. VERDICT on the oracle: ROBUST / MARGINAL / BROKEN, one-line why.
5. FIX: The single best concrete fix, in order of preference: (a) replace timing with a
   counting invariant if one exists in this task's domain (say WHICH quantity to count),
   (b) in-run paired controls with a ratio threshold and guard band (specify the ratio),
   (c) scale the workload so separation >= 5x. Give the exact change, not generalities.

Output ONLY this JSON (no prose, no fence):
{"task":"...", "discriminator":"timing|counting|mixed", "threshold_source":"...",
 "observed_separation":"...", "observed_variance":"...", "flip_risk_samples":["job/..."],
 "verdict":"ROBUST|MARGINAL|BROKEN", "why":"<=2 sentences",
 "fix":{"type":"counting|paired-control|workload","detail":"exact change"}}
Also save the same JSON as artifact oracleaudit-<task>.json."""

def dispatch(task):
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are a rigorous benchmark-methodology auditor. Read the attached bundle fully. Final message = ONLY the JSON object.",
         "--goal", GOAL, "--attach", f"data/oraclebundles/{task}.json"],
        capture_output=True, text=True, timeout=180)
    try:
        d = json.loads(r.stdout)
        return {"task": task, "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"task": task, "error": (r.stdout + r.stderr)[-200:]}

if __name__ == "__main__":
    tasks = sys.argv[1:] or sorted(os.path.basename(p)[:-5] for p in glob.glob("data/oraclebundles/*.json"))
    with open("data/manifest_oracleaudit.jsonl", "a") as mf:
        for t in tasks:
            rec = dispatch(t)
            mf.write(json.dumps(rec) + "\n"); mf.flush()
            print(f"{t:30} -> {rec.get('run_id', 'ERR: ' + rec.get('error',''))}", flush=True)
