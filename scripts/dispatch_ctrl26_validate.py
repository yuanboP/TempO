"""Independent dual-reference validation for the 11 post-cutoff control tasks.
One nodus agent per task: run setup.sh, apply reference_naive -> oracle, reset,
apply reference_careful -> oracle. Report measured verdict+metric for both.
(Do NOT trust builder self-reports — R2 lesson.)

Usage: NODUS_API_KEY=... python3 scripts/dispatch_ctrl26_validate.py
Appends data/manifest_ctrl26_validate.jsonl.
"""
import json, os, subprocess, glob

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"
MANIFEST = "data/manifest_ctrl26_validate.jsonl"

GOAL = """You are validating ONE benchmark task package. All its files are attached to this run
(instruction.md, task.toml, setup.sh, an oracle script, and two reference solutions named
reference_naive.* and reference_careful.*; possibly package.json manifest).

Steps (work in your sandbox; you have network for setup):
1. Read setup.sh; run it (it clones a repo at a pinned commit and installs deps). If it assumes a
   particular workdir, adapt paths. If setup fails, diagnose briefly and report buildable=no.
2. Apply reference_naive (it is a patch or a script — inspect it), then run the oracle. Record the
   VERDICT (PASS/FAIL + reason) and the raw metric numbers the oracle prints.
3. Reset the workspace to the post-setup state (git stash/checkout or re-apply from clean copy).
4. Apply reference_careful, run the oracle again. Record verdict + metrics.
5. Judgment: discriminates = (naive is functionally correct but FAIL(regressed)) AND
   (careful is PASS(efficient)). If either reference fails FUNCTIONALLY, that is a broken
   reference or broken oracle — say which, with the error.

Output ONLY this JSON (no prose, no fence):
{{"task": "{task}",
  "buildable": "yes|no + one line",
  "naive": {{"verdict": "...", "metric": "raw numbers"}},
  "careful": {{"verdict": "...", "metric": "raw numbers"}},
  "discriminates": true/false,
  "notes": "anything broken or suspicious, one-two lines"}}"""

INSTR = ("You validate benchmark task packages hands-on. Actually run everything; never guess "
         "numbers. Final message = ONLY the JSON object.")

def dispatch(tdir):
    task = os.path.basename(tdir)
    files = [f for f in glob.glob(tdir + "/*") if os.path.isfile(f)]
    cmd = ["nodus", "run", "--agent", AGENT, "--instructions", INSTR,
           "--goal", GOAL.format(task=task)]
    for f in files:
        cmd += ["--attach", f]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
    try:
        d = json.loads(r.stdout); rid = (d.get("run") or d).get("id")
    except Exception:
        return {"task": task, "error": (r.stdout + r.stderr)[-150:]}
    return {"task": task, "run_id": rid}

if __name__ == "__main__":
    done = set()
    if os.path.exists(MANIFEST):
        done = {json.loads(l)["task"] for l in open(MANIFEST) if "run_id" in l}
    with open(MANIFEST, "a") as mf:
        for tdir in sorted(glob.glob("tasks_ctrl26/perfprep-*")):
            task = os.path.basename(tdir)
            if task in done: print(f"{task:40} skip"); continue
            out = dispatch(tdir)
            mf.write(json.dumps(out) + "\n"); mf.flush()
            print(f"{task:40} -> {out.get('run_id') or 'ERROR: '+out.get('error','')}", flush=True)
