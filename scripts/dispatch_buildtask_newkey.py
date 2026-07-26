"""Re-dispatch round-2 buildtask candidates on the NEW nodus key/agent (old runs are 404).
Agent 4c61677a-… default model = kindle-alpha-api (the ONLY model this key may use — see AGENTS.md).
Batch-limited so we can start small. Appends to manifest_buildtask_newkey.jsonl (skips already-dispatched repo+sha).

Usage: NODUS_API_KEY=... GH_RESEARCH_TOKEN=$(gh auth token) BATCH=10 python3 scripts/dispatch_buildtask_newkey.py
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "scripts")
import dispatch_buildtask as bt          # reuse GOAL + SPEC building

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"   # equile.tech, default kindle-alpha-api
TOKEN = os.environ["GH_RESEARCH_TOKEN"]
BATCH = int(os.environ.get("BATCH", "10"))
MANIFEST = "data/manifest_buildtask_newkey.jsonl"
INSTR = ("You BUILD a runnable Harbor 2.0 task. Work in your sandbox. Follow the BLACK-BOX oracle rule "
         "strictly. Final message = the task package (files) + a validation report."
         " IMPORTANT: FIRST run: export GH_TOKEN=" + TOKEN +
         " ; use it for any github.com API/clone auth to avoid rate limits.")
SPEC_KEYS = ("library","repo","feature_pr","before_sha","feature_prompt","hidden_prep",
             "naive_impl","why_naive_slow","perf_workload","expected_slowdown","build","eval_oracle")

def dispatch(s):
    goal = bt.GOAL.format(spec=json.dumps({k: s.get(k) for k in SPEC_KEYS}, indent=1),
                          repo=s.get("repo",""), before_sha=s.get("before_sha",""))
    # NOTE: no --model → agent default (kindle-alpha-api). Rule: this key may run ONLY kindle-alpha-api.
    r = subprocess.run(["nodus","run","--agent",AGENT,"--instructions",INSTR,"--goal",goal],
                       capture_output=True, text=True, timeout=180, env={**os.environ})
    try:
        d=json.loads(r.stdout); rid=(d.get("run") or d).get("id")
    except Exception: rid=None
    return {"repo":s.get("repo"),"feature_pr":s.get("feature_pr"),"before_sha":s.get("before_sha"),"run_id":rid}

# same selection as original: strong (score>=9), dedup by (repo, before_sha)
cands=[json.loads(l) for l in open("data/deepdive_round2.jsonl")]
strong=[c for c in cands if c.get("_score",0)>=9]
for c in strong: c.setdefault("feature_prompt", c.get("feature_prompt") or c.get("feature",""))
seen=set(); uniq=[]
for c in strong:
    k=(c.get("repo"),c.get("before_sha"))
    if k in seen or not c.get("before_sha"): continue
    seen.add(k); uniq.append(c)

# skip already-dispatched (resume-safe)
done=set()
if os.path.exists(MANIFEST):
    for l in open(MANIFEST):
        try: r=json.loads(l); done.add((r.get("repo"),r.get("before_sha")))
        except Exception: pass
todo=[c for c in uniq if (c.get("repo"),c.get("before_sha")) not in done][:BATCH]
print(f"总强候选 {len(uniq)}, 已派 {len(done)}, 本批派 {len(todo)} (BATCH={BATCH})")
if not todo: sys.exit(0)

with ThreadPoolExecutor(max_workers=10) as ex:
    res=list(ex.map(dispatch, todo))
with open(MANIFEST,"a") as f:
    for r in res: f.write(json.dumps(r)+"\n")
ok=[r for r in res if r["run_id"]]
print(f"dispatched {len(ok)}/{len(todo)}  →  {MANIFEST}")
for r in res:
    if not r["run_id"]: print("  ERR", r["repo"], r["feature_pr"])
