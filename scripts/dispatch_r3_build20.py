"""Build 20 selected R3 (2nd-review-passed) strong-trap cases via nodus (kindle-alpha-api ONLY)."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "scripts")
import dispatch_buildtask as bt
AGENT="4c61677a-ddc6-4c44-821b-ae9bf737dde8"; TOKEN=os.environ.get("GH_RESEARCH_TOKEN","")
MANIFEST="data/manifest_r3_build20.jsonl"; CASES=json.load(open("/tmp/r3_build20.json"))
SPEC_KEYS=("library","repo","feature_pr","before_sha","mechanism","feature_prompt","hidden_prep","naive_impl","why_naive_slow","perf_workload","expected_slowdown","build","eval_oracle")
INSTR="You BUILD a runnable Harbor 2.0 task. Follow the BLACK-BOX oracle rule strictly. FIRST run: export GH_TOKEN="+TOKEN+" for github. Output each file as a separate artifact + a validation report."
def dispatch(s):
    goal=bt.GOAL.format(spec=json.dumps({k:s.get(k) for k in SPEC_KEYS},indent=1),repo=s.get("repo",""),before_sha=s.get("before_sha",""))
    r=subprocess.run(["nodus","run","--agent",AGENT,"--instructions",INSTR,"--goal",goal],capture_output=True,text=True,timeout=180,env={**os.environ})
    try: rid=(json.loads(r.stdout).get("run") or json.loads(r.stdout)).get("id")
    except Exception: rid=None
    return {"library":s.get("library"),"before_sha":s.get("before_sha"),"mechanism":s.get("mechanism"),"run_id":rid}
done=set()
if os.path.exists(MANIFEST):
    for l in open(MANIFEST):
        try: m=json.loads(l); done.add((m["library"],m["before_sha"]))
        except Exception: pass
todo=[c for c in CASES if (c.get("library"),c.get("before_sha")) not in done]
print(f"R3 build20: {len(todo)} 派发")
with ThreadPoolExecutor(max_workers=20) as ex: res=list(ex.map(dispatch,todo))
with open(MANIFEST,"a") as f:
    for r in res: f.write(json.dumps(r)+"\n")
print(f"dispatched {sum(1 for r in res if r['run_id'])}/{len(todo)} -> {MANIFEST}")
