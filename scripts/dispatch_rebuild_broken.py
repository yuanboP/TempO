"""Rebuild the 6 grok-diagnosed BROKEN round-1 tasks via nodus (new key, kindle-alpha-api only).
Packages each task's CURRENT files + the diagnosed bug, asks the agent to rebuild clean.
Output format = separate-file artifacts (harvest with harvest_buildtask_newkey.py-style).

Usage: NODUS_API_KEY=... GH_RESEARCH_TOKEN=$(gh auth token) python3 scripts/dispatch_rebuild_broken.py
"""
import json, os, subprocess
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"   # equile.tech, default kindle-alpha-api (ONLY allowed model)
TOKEN = os.environ["GH_RESEARCH_TOKEN"]
MANIFEST = "data/manifest_rebuild_broken.jsonl"

DIAGNOSES = {
 "perfprep-icu4x-litemap-entry":   "The careful reference / oracle calls `into_mut` on a `&mut` borrow, causing a Rust E0507 'cannot move out of borrowed content' — the reference does not compile, so careful never passes.",
 "perfprep-msal-js-verify-sso":    "The oracle discriminates via the INTERNAL symbol `isSsoCapable` (a private confound not pinned in instruction.md). A correct implementation using a different internal name is mis-judged. Rebuild the oracle to measure a BLACK-BOX observable, or pin the exact public contract in instruction.md.",
 "perfprep-netty-http2-data":      "The Maven build is missing the surefire plugin config, so the test phase cannot run and the oracle can't validate — build/env bug, not a task-logic bug.",
 "perfprep-tornado-streaming-body":"The oracle/test runs without PYTHONPATH set, so importing the tornado package under test fails — env wiring bug. careful never gets to run.",
 "perfprep-junit-extension-filter":"The sandbox has no python3 available for the oracle script to run — env/toolchain bug. Ensure the oracle's interpreter is installed/available in setup.",
 "perfprep-sphinx-remote-images":  "The oracle invokes the wrong python path (interpreter not found / wrong venv), so it never executes — env wiring bug.",
}

GOAL_TMPL = """You are REBUILDING an EXISTING Harbor / Terminal-Bench 2.0 benchmark task that is currently BROKEN.
Work in your sandbox (git, node, python, network available). FIRST run: export GH_TOKEN={token}

## The diagnosed defect (fix THIS)
{bug}

## The task's CURRENT files (rebuild from these; keep the SAME user feature + the SAME performance signal)
{files}

## Your job
Rebuild the task so it actually runs end-to-end:
1. FIX the diagnosed defect above (make the careful reference compile/run and PASS).
2. Preserve the ORIGINAL user-facing feature (instruction.md intent) and the SAME perf discriminator.
3. Enforce the BLACK-BOX oracle rule: the oracle must drive/measure the agent's code through ONLY public,
   documented surface (public names, CLI output, requests, wall-clock, allocation/call counts via public
   hooks). NEVER depend on a private/internal symbol name or an un-pinned return shape. If a name/shape is
   essential, pin it verbatim in instruction.md. A DIFFERENT-BUT-CORRECT implementation must pass functional.
4. Separate verdict gates: functional fail => FAIL(correctness) (NEVER FAIL(regressed)); only emit
   FAIL(regressed) when functionally correct but perf metric is bad.
5. Provide BOTH reference solutions (naive = correct-but-skips-prep, careful = perf-preserving) and RUN the
   oracle on both to PROVE discrimination: naive -> regressed, careful -> efficient, both functionally correct.
6. Airgap: agent phase network_mode="no-network"; environment/setup phase network_mode="public".

## Output: actually build+validate it, then write EACH file as a SEPARATE artifact:
   task.toml, setup.sh, instruction.md, oracle.<ext>, reference_naive.<ext>, reference_careful.<ext>
Also print a short validation report (naive metric, careful metric, ratio, both_correct) as your final message.
"""

def read_task(name):
    d=f"tasks/{name}"; out=[]
    for root,_,fs in os.walk(d):
        for f in sorted(fs):
            p=os.path.join(root,f); rel=os.path.relpath(p,d)
            try: c=open(p,encoding="utf-8",errors="ignore").read()
            except Exception: continue
            if len(c)>16000: c=c[:16000]+"\n...(truncated)..."
            out.append(f"### {rel}\n```\n{c}\n```")
    return "\n\n".join(out)

def dispatch(name):
    goal=GOAL_TMPL.format(token=TOKEN, bug=DIAGNOSES[name], files=read_task(name))
    instr=("You REBUILD one broken Harbor 2.0 task. Fix the diagnosed defect, follow the BLACK-BOX oracle "
           "rule, validate both references, output each file as a separate artifact.")
    r=subprocess.run(["nodus","run","--agent",AGENT,"--instructions",instr,"--goal",goal],
                     capture_output=True,text=True,timeout=180,env={**os.environ})
    try: rid=(json.loads(r.stdout).get("run") or json.loads(r.stdout)).get("id")
    except Exception: rid=None
    return {"task":name,"run_id":rid}

# resume-safe
done=set()
if os.path.exists(MANIFEST):
    for l in open(MANIFEST):
        try: done.add(json.loads(l).get("task"))
        except Exception: pass
todo=[t for t in DIAGNOSES if t not in done]
print(f"重建 {len(todo)} 个坏题 (已派 {len(done)})")
with ThreadPoolExecutor(max_workers=6) as ex:
    res=list(ex.map(dispatch, todo))
with open(MANIFEST,"a") as f:
    for r in res: f.write(json.dumps(r)+"\n")
ok=[r for r in res if r["run_id"]]
print(f"dispatched {len(ok)}/{len(todo)}  ->  {MANIFEST}")
for r in res:
    if not r["run_id"]: print("  ERR", r["task"])
