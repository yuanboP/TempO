"""Advance the pipeline with a GitHub token injected (fixes the 403 rate-limit timeouts).
- DEEP->BUILD: dispatch buildtask for named probe-clean high-build specs.
- BROAD->DEEP: dispatch deepdive for all low-contamination candidates not yet deep-dived.
Token is read from env GH_RESEARCH_TOKEN (NEVER written to any file) and injected into the
agent instructions so it uses `gh api` (authenticated = 5000/hr vs 60/hr unauth).
All on healthy agent 92aa7471 (maxConcurrency=30 → queues behind the running 48).
Usage: GH_RESEARCH_TOKEN=$(gh auth token) python3 scripts/advance.py
"""
import json, subprocess, os, importlib.util, time

AGENT = "92aa7471-cbd2-4141-a46c-01624598ff5a"
TOKEN = os.environ["GH_RESEARCH_TOKEN"]
BUILD_LIBS = ["OCaml", "Astro", "Composer", "Symfony Security", "Ibis", "MobX", "reqwest", "vite", "NumPy", "Material UI"]

def load(path):
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3], path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

bt = load("scripts/dispatch_buildtask.py")
dd = load("scripts/dispatch_deepdive.py")

AUTH = (" IMPORTANT: to avoid GitHub API rate limits (unauth 60/hr -> you WILL hit 403s and stall), "
        "FIRST run in your shell: export GH_TOKEN=" + TOKEN + " ; then use `gh api <path>` or "
        "`curl -H \"Authorization: Bearer $GH_TOKEN\"` for EVERY github.com API call (authenticated = 5000/hr).")

def run(goal, instr):
    r = subprocess.run(["nodus", "run", "--agent", AGENT, "--instructions", instr + AUTH, "--goal", goal],
                       capture_output=True, text=True, timeout=120, env={**os.environ})
    try:
        d = json.loads(r.stdout); return (d.get("run") or d).get("id")
    except Exception:
        return None

if __name__ == "__main__":
    specs = {s.get("library"): s for s in (json.loads(l) for l in open("data/perfprep_specs.jsonl"))}
    cands = [json.loads(l) for l in open("data/perfprep_candidates_final.jsonl")]
    spec_libs = set(specs)

    # DEEP -> BUILD
    build_goal = bt.GOAL  # note: bt.dispatch formats it; we replicate with token instr
    build_instr = "Expert engineer. Actually clone, build, and validate in the sandbox. Do NOT look up the PR/solution online. End with ONLY the JSON object."
    with open("data/manifest_buildtask.jsonl", "a") as mf:
        for lib in BUILD_LIBS:
            s = specs.get(lib) or next((v for k, v in specs.items() if lib.lower() in k.lower()), None)
            if not s:
                print(f"  BUILD {lib}: no spec"); continue
            goal = bt.GOAL.format(spec=json.dumps({k: s.get(k) for k in ("library","repo","feature_pr","before_sha","feature_prompt","hidden_prep","naive_impl","why_naive_slow","perf_workload","expected_slowdown","build","eval_oracle")}, indent=1),
                                  repo=s.get("repo",""), before_sha=s.get("before_sha",""))
            rid = run(goal, build_instr)
            mf.write(json.dumps({"library": s.get("library"), "run_id": rid, "phase": "build_v2"}) + "\n"); mf.flush()
            print(f"  BUILD {s.get('library'):18} -> {rid}", flush=True); time.sleep(2)

    # BROAD -> DEEP: all low-contamination candidates not yet deep-dived
    todeep = [c for c in cands if c.get("library") not in spec_libs and str(c.get("contamination","")).startswith("low")]
    print(f"\nBROAD->DEEP: {len(todeep)} low-contam candidates")
    with open("data/manifest_deepdive.jsonl", "a") as mf:
        for c in todeep:
            goal = dd.GOAL.format(library=c.get("library",""), repo=c.get("repo","") or "", feature_ref=c.get("feature_ref",""),
                                  feature=(c.get("feature") or "")[:300], perf_prep=(c.get("perf_prep") or "")[:300],
                                  before_sha=c.get("before_sha",""), workload=(c.get("workload") or "")[:200])
            rid = run(goal, "Precise software-archaeology assistant. GitHub API only, no whole diffs. Final message = ONLY the JSON object.")
            mf.write(json.dumps({"library": c.get("library"), "feature_ref": c.get("feature_ref"), "run_id": rid, "phase": "deep_v2"}) + "\n"); mf.flush()
            print(f"  DEEP  {str(c.get('library'))[:18]:18} -> {rid}", flush=True); time.sleep(2)
