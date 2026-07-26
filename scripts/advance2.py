"""Round 2 pipeline advance, token-injected, on healthy agent 92aa7471 (cap 20).
- DEEP: deep-dive the probe-clean candidates (from data/probe_candidates.jsonl contaminated=false).
- BUILD: buildtask for ready specs not yet attempted (+ retry the 3 failed build_v2: OCaml/vite/Astro).
Token from env GH_RESEARCH_TOKEN (never written to disk). Reads probe_candidates + candidates_final + specs.
Usage: GH_RESEARCH_TOKEN=$(gh auth token) python3 scripts/advance2.py
"""
import json, subprocess, os, importlib.util, time

AGENT="92aa7471-cbd2-4141-a46c-01624598ff5a"; TOKEN=os.environ["GH_RESEARCH_TOKEN"]
ATTEMPTED={"lodash","pandas","webpack","junit","composer","symfony","ibis","mobx","reqwest","numpy","mui",
           "ocaml","astro","vite","material ui","symfony security"}  # already built or build-attempted
RETRY_BUILD={"OCaml","vitejs/vite","Astro"}

def load(p):
    s=importlib.util.spec_from_file_location(os.path.basename(p)[:-3],p); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
bt=load("scripts/dispatch_buildtask.py"); dd=load("scripts/dispatch_deepdive.py")
AUTH=(" IMPORTANT: to avoid GitHub API rate limits (unauth 60/hr -> 403s stall), FIRST run: export GH_TOKEN="+TOKEN+
      " ; then use `gh api <path>` or `curl -H \"Authorization: Bearer $GH_TOKEN\"` for EVERY github.com API call.")
def run(goal,instr):
    r=subprocess.run(["nodus","run","--agent",AGENT,"--instructions",instr+AUTH,"--goal",goal],capture_output=True,text=True,timeout=120,env={**os.environ})
    try: d=json.loads(r.stdout); return (d.get("run") or d).get("id")
    except Exception: return None

if __name__=="__main__":
    cands={(c.get("library"),c.get("feature_ref")):c for c in (json.loads(l) for l in open("data/perfprep_candidates_final.jsonl"))}
    clean=[json.loads(l) for l in open("data/probe_candidates.jsonl") if not json.loads(l).get("contaminated")]
    specs={s.get("library"):s for s in (json.loads(l) for l in open("data/perfprep_specs.jsonl"))}

    # DEEP: probe-clean candidates
    with open("data/manifest_deepdive.jsonl","a") as mf:
        n=0
        for r in clean:
            c=cands.get((r["library"],r.get("feature_ref"))) or next((v for k,v in cands.items() if k[0]==r["library"]),None)
            if not c: continue
            goal=dd.GOAL.format(library=c.get("library",""),repo=c.get("repo","") or "",feature_ref=c.get("feature_ref",""),
                                feature=(c.get("feature") or "")[:300],perf_prep=(c.get("perf_prep") or "")[:300],
                                before_sha=c.get("before_sha",""),workload=(c.get("workload") or "")[:200])
            rid=run(goal,"Precise software-archaeology assistant. GitHub API only, no whole diffs. Final message = ONLY the JSON object.")
            mf.write(json.dumps({"library":c.get("library"),"feature_ref":c.get("feature_ref"),"run_id":rid,"phase":"deep_v3"})+"\n"); mf.flush()
            n+=1; print(f"  DEEP {str(c.get('library'))[:20]:20} -> {rid}",flush=True); time.sleep(2)
        print(f"DEEP dispatched {n}")

    # BUILD: ready specs not yet attempted (+ retries)
    bi="Expert engineer. Actually clone, build, and validate in the sandbox. Do NOT look up the PR/solution online. End with ONLY the JSON object."
    with open("data/manifest_buildtask.jsonl","a") as mf:
        n=0
        for lib,s in specs.items():
            key=str(lib).lower()
            attempted=any(a in key for a in ATTEMPTED)
            if attempted and lib not in RETRY_BUILD: continue
            if not str(s.get("buildability","")).startswith(("high","med")): continue
            goal=bt.GOAL.format(spec=json.dumps({k:s.get(k) for k in ("library","repo","feature_pr","before_sha","feature_prompt","hidden_prep","naive_impl","why_naive_slow","perf_workload","expected_slowdown","build","eval_oracle")},indent=1),
                                repo=s.get("repo",""),before_sha=s.get("before_sha",""))
            rid=run(goal,bi)
            mf.write(json.dumps({"library":lib,"run_id":rid,"phase":"build_v3"})+"\n"); mf.flush()
            n+=1; print(f"  BUILD {str(lib)[:18]:18} -> {rid}",flush=True); time.sleep(2)
        print(f"BUILD dispatched {n}")
