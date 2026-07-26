"""Fix 3 healthy-24 tasks whose CORRECTNESS gate is over-strict (white-box / private-symbol /
unpinned-shape) and mis-fails correct agent solutions. nodus, new agent (kindle-alpha-api ONLY).
SHORT prompt + task ATTACHED (per user: don't embed files, first input explodes).
Writes data/manifest_oraclefix.jsonl. Harvest with harvest_nodus_generic.py (separate-file artifacts).

Usage: NODUS_API_KEY=... GH_RESEARCH_TOKEN=$(gh auth token) python3 scripts/dispatch_oraclefix.py
"""
import json, os, subprocess
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"   # equile.tech, default kindle-alpha-api
TOKEN = os.environ.get("GH_RESEARCH_TOKEN", "")
MANIFEST = "data/manifest_oraclefix.jsonl"

DIAG = {
 "perfprep-numpy-ufunc-signatures":
   "The oracle counts calls to a PRIVATE internal function (numpy._core._internal._ufunc_inspect_signature_build...). A correct impl that uses a different internal name is counted as 0 and mis-judged FAIL(correctness).",
 "perfprep-symfony-security-csrf":
   "The oracle asserts an EXACT output shape that instruction.md never pins, so correct solutions with a slightly different return structure fail the functional check.",
 "perfprep-celery-result-exists":
   "17/18 attempts FAIL(correctness) — abnormally high. The functional gate is almost certainly over-strict (depends on an internal symbol / exact shape not pinned in instruction), mis-failing correct solutions.",
}

def goal(task):
    return ("An attached .tgz in your workspace is a benchmark task whose CORRECTNESS gate is TOO STRICT and "
            "mis-fails correct agent solutions. First run: export GH_TOKEN=" + TOKEN + ".\n"
            "Diagnosis: " + DIAG[task] + "\n"
            "Fix: find+extract the .tgz; run setup.sh (clones repo, network OK); rewrite the oracle so its "
            "FUNCTIONAL/correctness check depends ONLY on PUBLIC black-box observables (public names, output "
            "values, CLI, request/call counts via public hooks) — never a private symbol name or an unpinned "
            "output shape. If a name/shape is truly required, pin it verbatim in instruction.md instead. Keep "
            "the performance discriminator unchanged.\n"
            "Prove it: naive => FAIL(regressed), careful => PASS(efficient), AND a DIFFERENT-but-correct "
            "implementation (different internal names/shape) PASSES the functional check.\n"
            "Output EACH fixed file as a SEPARATE artifact: task.toml, instruction.md, oracle.<ext>, "
            "reference_naive.<ext>, reference_careful.<ext>. Final message = short JSON report "
            '{"task":"...","naive":"...","careful":"...","diff_impl_passes_functional":true,"fixed":true,"note":"..."}')

def dispatch(task):
    tar=f"/tmp/oraclefix/{task}.tgz"
    r=subprocess.run(["nodus","run","--agent",AGENT,"--attach",tar,
                      "--instructions","Fix the attached task's over-strict correctness gate. Output the fixed files as artifacts + the JSON.",
                      "--goal",goal(task)],
                     capture_output=True,text=True,timeout=180,env={**os.environ})
    try: rid=(json.loads(r.stdout).get("run") or json.loads(r.stdout)).get("id")
    except Exception: rid=None
    return {"task":task,"run_id":rid}

done=set()
if os.path.exists(MANIFEST):
    for l in open(MANIFEST):
        try: done.add(json.loads(l).get("task"))
        except Exception: pass
todo=[t for t in DIAG if t not in done]
print(f"oracle-fix 派发: {len(todo)} 个")
with ThreadPoolExecutor(max_workers=3) as ex:
    res=list(ex.map(dispatch, todo))
with open(MANIFEST,"a") as f:
    for r in res: f.write(json.dumps(r)+"\n")
ok=[r for r in res if r["run_id"]]
print(f"dispatched {len(ok)}/{len(todo)}  ->  {MANIFEST}")
for r in res:
    if not r["run_id"]: print("  ERR", r["task"])
