"""Build post-cutoff CONTROL tasks from ctrl2026 mining candidates (best candidate per
task_origin). Reuses dispatch_buildtask.GOAL. Task names get -c26 suffix.

Usage: NODUS_API_KEY=<key> GH_RESEARCH_TOKEN=$(gh auth token) python3 scripts/dispatch_buildtask_ctrl2026.py
Appends data/manifest_buildtask_ctrl2026.jsonl.
"""
import json, os, subprocess, sys
sys.path.insert(0, "scripts")
import dispatch_buildtask as bt

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"
TOKEN = os.environ["GH_RESEARCH_TOKEN"]
MANIFEST = "data/manifest_buildtask_ctrl2026.jsonl"
SPEC_KEYS = ("library","repo","feature_pr","sha","before_sha","merged_date","feature_prompt",
             "hidden_prep","mechanism_similarity","naive_impl","why_naive_slow","perf_workload",
             "expected_slowdown","self_contained","buildability")
INSTR = ("You BUILD a runnable Harbor 2.0 task. Work in your sandbox. Follow the BLACK-BOX oracle rule "
         "and the VERDICT rule strictly. This is a POST-CUTOFF CONTROL task: the source commit is from "
         "2026 and must NOT be discoverable by the exam agent (strip .git, airgap the agent phase). "
         "Name the task 'perfprep-<library>-<short>-c26'. Final message = ONLY the JSON package."
         " IMPORTANT: FIRST run: export GH_TOKEN=" + TOKEN +
         " ; use it for any github.com API/clone auth to avoid rate limits.")

def best_per_origin():
    seen = {}
    for line in open("data/ctrl2026_candidates.jsonl"):
        c = json.loads(line)
        if c.get("no_candidates"): continue
        seen.setdefault(c["task_origin"], c)   # first listed = miner's best
    return seen

def dispatch(origin, c):
    spec = {k: c.get(k) for k in SPEC_KEYS}
    goal = bt.GOAL.format(spec=json.dumps(spec, indent=1),
                          repo=c.get("repo",""), before_sha=c.get("before_sha",""))
    r = subprocess.run(["nodus","run","--agent",AGENT,"--instructions",INSTR,"--goal",goal],
                       capture_output=True, text=True, timeout=180)
    try:
        d = json.loads(r.stdout); rid = (d.get("run") or d).get("id")
    except Exception:
        return {"task_origin": origin, "error": (r.stdout + r.stderr)[-200:]}
    return {"task_origin": origin, "repo": c.get("repo"), "sha": c.get("sha"),
            "merged_date": c.get("merged_date"), "run_id": rid}

if __name__ == "__main__":
    done = set()
    if os.path.exists(MANIFEST):
        done = {json.loads(l)["task_origin"] for l in open(MANIFEST) if "run_id" in l}
    with open(MANIFEST, "a") as mf:
        for origin, c in best_per_origin().items():
            if origin in done:
                print(f"{origin:26} skip"); continue
            out = dispatch(origin, c)
            mf.write(json.dumps(out) + "\n"); mf.flush()
            print(f"{origin:26} {str(c.get('merged_date'))[:10]} -> {out.get('run_id') or 'ERROR: '+out.get('error','')}", flush=True)
