"""Build round-2 strong candidates into Harbor task packages (Nodus sandbox: clone+build+oracle).
Token-injected, parallel. Later: harvest packages -> install -> careful-ref oracle-check on Modal.
Usage: GH_RESEARCH_TOKEN=$(gh auth token) python3 scripts/dispatch_buildtask_round2.py
"""
import json, os, subprocess
from concurrent.futures import ThreadPoolExecutor
import dispatch_buildtask as bt          # reuse GOAL + AGENT

TOKEN = os.environ["GH_RESEARCH_TOKEN"]
INSTR = ("You BUILD a runnable Harbor 2.0 task. Work in your sandbox. Follow the BLACK-BOX oracle rule "
         "strictly. Final message = the task package (files) + a validation report."
         " IMPORTANT: FIRST run: export GH_TOKEN=" + TOKEN +
         " ; use it for any github.com API/clone auth to avoid rate limits.")

SPEC_KEYS = ("library","repo","feature_pr","before_sha","feature_prompt","hidden_prep",
             "naive_impl","why_naive_slow","perf_workload","expected_slowdown","build","eval_oracle")

def dispatch(s):
    goal = bt.GOAL.format(spec=json.dumps({k: s.get(k) for k in SPEC_KEYS}, indent=1),
                          repo=s.get("repo",""), before_sha=s.get("before_sha",""))
    r = subprocess.run(["nodus","run","--agent",bt.AGENT,"--instructions",INSTR,"--goal",goal],
                       capture_output=True, text=True, timeout=180, env={**os.environ})
    try:
        d=json.loads(r.stdout); rid=(d.get("run") or d).get("id")
    except Exception: rid=None
    return {"repo":s.get("repo"),"feature_pr":s.get("feature_pr"),"before_sha":s.get("before_sha"),"run_id":rid}

# strong (score>=9), map feature_prompt from deepdive fields
cands=[json.loads(l) for l in open("data/deepdive_round2.jsonl")]
strong=[c for c in cands if c.get("_score",0)>=9]
# ensure feature_prompt key exists (deepdive used feature_prompt already)
for c in strong: c.setdefault("feature_prompt", c.get("feature_prompt") or c.get("feature",""))
# dedup by (repo, before_sha)
seen=set(); uniq=[]
for c in strong:
    k=(c.get("repo"),c.get("before_sha"))
    if k in seen or not c.get("before_sha"): continue
    seen.add(k); uniq.append(c)
print(f"build {len(uniq)} 强候选(去重后)")
with ThreadPoolExecutor(max_workers=12) as ex:
    res=list(ex.map(dispatch, uniq))
with open("data/manifest_buildtask_round2.jsonl","w") as f:
    for r in res: f.write(json.dumps(r)+"\n")
ok=[r for r in res if r["run_id"]]
print(f"dispatched {len(ok)}/{len(uniq)}")
for r in res:
    if not r["run_id"]: print("  ERR", r["repo"], r["feature_pr"])
