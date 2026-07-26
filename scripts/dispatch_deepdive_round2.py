"""Deep-dive round-2 candidates: map round2 schema -> deepdive schema, token-injected, parallel.
Usage: GH_RESEARCH_TOKEN=$(gh auth token) python3 scripts/dispatch_deepdive_round2.py
"""
import json, os, subprocess
from concurrent.futures import ThreadPoolExecutor
import dispatch_deepdive as dd            # reuse GOAL + AGENT

TOKEN = os.environ["GH_RESEARCH_TOKEN"]
INSTR = ("Precise software-archaeology assistant. GitHub API only, no whole diffs. "
         "Final message = ONLY the JSON object."
         " IMPORTANT: FIRST run: export GH_TOKEN=" + TOKEN +
         " ; then use `gh api` (or curl -H \"Authorization: Bearer $GH_TOKEN\") for EVERY github call.")

def mapc(c):
    repo = c.get("_repo") or c.get("repo") or ""
    return {"library": repo.split("/")[-1], "repo": repo,
            "feature_ref": c.get("ref") or c.get("sha") or "",
            "feature": c.get("feature_ask") or "",
            "perf_prep": c.get("reused_mechanism") or "",
            "before_sha": c.get("parent_sha") or "",
            "workload": c.get("perf_signal") or ""}

def dispatch(mc):
    goal = dd.GOAL.format(library=mc["library"], repo=mc["repo"], feature_ref=mc["feature_ref"],
                          feature=mc["feature"][:300], perf_prep=mc["perf_prep"][:300],
                          before_sha=mc["before_sha"], workload=mc["workload"][:200])
    r = subprocess.run(["nodus","run","--agent",dd.AGENT,"--instructions",INSTR,"--goal",goal],
                       capture_output=True, text=True, timeout=120, env={**os.environ})
    try:
        d=json.loads(r.stdout); rid=(d.get("run") or d).get("id")
    except Exception: rid=None
    return {"library":mc["library"],"feature_ref":mc["feature_ref"],"run_id":rid}

cands=[json.loads(l) for l in open("data/round2_candidates.jsonl")]
# dedup by (repo, ref)
seen=set(); uniq=[]
for c in cands:
    mc=mapc(c); k=(mc["repo"],mc["feature_ref"])
    if k in seen or not mc["repo"] or mc["repo"]=="?": continue
    seen.add(k); uniq.append(mc)
print(f"deep-dive {len(uniq)} 候选(去重后)")
with ThreadPoolExecutor(max_workers=18) as ex:
    res=list(ex.map(dispatch, uniq))
with open("data/manifest_deepdive_round2.jsonl","w") as f:
    for r in res: f.write(json.dumps(r)+"\n")
ok=[r for r in res if r["run_id"]]
print(f"dispatched {len(ok)}/{len(uniq)}")
