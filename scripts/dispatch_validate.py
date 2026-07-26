"""Delegate task VALIDATION to nodus (new agent, kindle-alpha-api ONLY — see AGENTS.md).
SHORT prompt + the task package ATTACHED (not embedded) so the first input never explodes.
Each agent: extract the attached .tgz, run setup, apply naive/careful refs, run oracle, report JSON.
Writes data/manifest_validate.jsonl.

Usage: NODUS_API_KEY=... GH_RESEARCH_TOKEN=$(gh auth token) python3 scripts/dispatch_validate.py
"""
import json, os, subprocess, glob
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"   # equile.tech, default kindle-alpha-api
TOKEN = os.environ.get("GH_RESEARCH_TOKEN", "")
MANIFEST = "data/manifest_validate.jsonl"
TARS = sorted(glob.glob("/tmp/validate/*.tgz"))

GOAL = ("An attached .tgz in your workspace is a benchmark task package. First run: export GH_TOKEN=" + TOKEN + ".\n"
        "Validate its oracle discriminates the two reference solutions.\n"
        "Steps: find and extract the .tgz; read task.toml + setup.sh; run setup.sh (clones repo at pinned sha, network OK); "
        "apply reference_naive.patch, run the oracle, record verdict+metric; git reset --hard; "
        "apply reference_careful.patch, run the oracle, record verdict+metric.\n"
        "Expected: naive => FAIL(regressed), careful => PASS(efficient), both functionally correct.\n"
        'Final message = ONLY JSON: {"task":"...","naive_verdict":"...","careful_verdict":"...","both_correct":true,"valid":true,"note":"short"}')
INSTR = "Validate the attached task package. Output ONLY the JSON."

def dispatch(tar):
    task = os.path.basename(tar).replace(".tgz","")
    r = subprocess.run(["nodus","run","--agent",AGENT,"--attach",tar,"--instructions",INSTR,"--goal",GOAL],
                       capture_output=True, text=True, timeout=180, env={**os.environ})
    try: rid=(json.loads(r.stdout).get("run") or json.loads(r.stdout)).get("id")
    except Exception: rid=None
    return {"task":task,"run_id":rid}

done=set()
if os.path.exists(MANIFEST):
    for l in open(MANIFEST):
        try: done.add(json.loads(l).get("task"))
        except Exception: pass
todo=[t for t in TARS if os.path.basename(t).replace(".tgz","") not in done]
print(f"验证派发: {len(todo)} 个 (已派 {len(done)})")
with ThreadPoolExecutor(max_workers=10) as ex:
    res=list(ex.map(dispatch, todo))
with open(MANIFEST,"a") as f:
    for r in res: f.write(json.dumps(r)+"\n")
ok=[r for r in res if r["run_id"]]
print(f"dispatched {len(ok)}/{len(todo)}  ->  {MANIFEST}")
for r in res:
    if not r["run_id"]: print("  ERR", r["task"])
