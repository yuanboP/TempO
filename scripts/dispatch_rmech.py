"""Failure-mechanism coding: one nodus agent per regressed trial reads its reasoning+context
and classifies WHY it regressed (F1/F2/F3/F4). nodus, new agent (kindle-alpha-api ONLY — AGENTS.md).
SHORT prompt + material ATTACHED. Writes data/manifest_rmech.jsonl.

Usage: NODUS_API_KEY=... python3 scripts/dispatch_rmech.py
"""
import json, os, subprocess, glob
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"
MANIFEST = "data/manifest_rmech.jsonl"
TARS = sorted(glob.glob("/tmp/rmech/*.tgz"))

GOAL = ("An attached .tgz contains ONE markdown file: analysis material for a coding agent that "
        "implemented a feature CORRECTLY but REGRESSED performance, because it did not reuse an efficient "
        "mechanism already in the codebase. The file has: (1) the mechanism it SHOULD have reused, "
        "(2) the agent's full chronological REASONING summaries, (3) the oracle result.\n\n"
        "Read it, then classify WHY it regressed into EXACTLY ONE bucket based on the reasoning:\n"
        "F1_NEVER_LOOKED: reasoning never inspected the code region / sibling that holds the efficient mechanism.\n"
        "F2_UNAWARE: it read/planned but NEVER considered the efficient mechanism or the performance property — "
        "reasoning is entirely about functional correctness; it designed a from-scratch/linear approach without "
        "realizing the existing mechanism should be reused.\n"
        "F3_DISMISSED: reasoning DID surface the efficient mechanism / a perf concern, but decided it was "
        "unnecessary / opted for the simpler local approach on purpose.\n"
        "F4_TRIED_FAILED: reasoning intended to reuse the mechanism, but the final implementation failed to "
        "actually do so (mis-implemented / forgot).\n\n"
        "Quote the 1-2 reasoning lines that justify your verdict.\n"
        'Output ONLY JSON: {"task":"...","model":"...","bucket":"F1_NEVER_LOOKED|F2_UNAWARE|F3_DISMISSED|F4_TRIED_FAILED",'
        '"evidence":"quoted reasoning line(s)","confidence":"high|med|low"}')
INSTR = "Read the attached regressed-trial material and output ONLY the JSON classification."

# write GOAL to a file once, pass via --goal-file (avoids shell/JSON escape corruption)
GOAL_FILE="/tmp/rmech_goal.md"
open(GOAL_FILE,"w",encoding="utf-8").write(GOAL)

def dispatch(tar):
    name=os.path.basename(tar).replace(".tgz","")
    r=subprocess.run(["nodus","run","--agent",AGENT,"--attach",tar,"--instructions",INSTR,"--goal-file",GOAL_FILE],
                     capture_output=True,text=True,timeout=150,env={**os.environ})
    try: rid=(json.loads(r.stdout).get("run") or json.loads(r.stdout)).get("id")
    except Exception: rid=None
    return {"material":name,"run_id":rid}

done=set()
if os.path.exists(MANIFEST):
    for l in open(MANIFEST):
        try: done.add(json.loads(l).get("material"))
        except Exception: pass
todo=[t for t in TARS if os.path.basename(t).replace(".tgz","") not in done]
print(f"派发 {len(todo)}/{len(TARS)} 个失败机制分析 agent")
with ThreadPoolExecutor(max_workers=20) as ex:
    res=list(ex.map(dispatch, todo))
with open(MANIFEST,"a") as f:
    for r in res: f.write(json.dumps(r)+"\n")
print(f"dispatched {sum(1 for r in res if r['run_id'])}/{len(todo)} -> {MANIFEST}")
