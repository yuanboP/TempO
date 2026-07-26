"""Failure-mechanism coding v2: material EMBEDDED in per-trial goal-file (no attach, no escaping).
Usage: NODUS_API_KEY=... python3 scripts/dispatch_rmech2.py
"""
import json, os, subprocess, glob
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"
MANIFEST = "data/manifest_rmech2.jsonl"
GOALS = sorted(glob.glob("/tmp/rmech_goals/*.txt"))
INSTR = "Read the material and classify why it regressed. Output ONLY the JSON."

def dispatch(gf):
    name=os.path.basename(gf).replace(".txt","")
    r=subprocess.run(["nodus","run","--agent",AGENT,"--instructions",INSTR,"--goal-file",gf],
                     capture_output=True,text=True,timeout=150,env={**os.environ})
    try: rid=(json.loads(r.stdout).get("run") or json.loads(r.stdout)).get("id")
    except Exception: rid=None
    return {"material":name,"run_id":rid}

done=set()
if os.path.exists(MANIFEST):
    for l in open(MANIFEST):
        try: done.add(json.loads(l).get("material"))
        except Exception: pass
todo=[g for g in GOALS if os.path.basename(g).replace(".txt","") not in done]
print(f"派发 {len(todo)}/{len(GOALS)} (材料内嵌 goal-file)")
with ThreadPoolExecutor(max_workers=20) as ex:
    res=list(ex.map(dispatch, todo))
with open(MANIFEST,"a") as f:
    for r in res: f.write(json.dumps(r)+"\n")
print(f"dispatched {sum(1 for r in res if r['run_id'])}/{len(todo)} -> {MANIFEST}")
