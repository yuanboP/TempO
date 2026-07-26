"""Build the selected MULTI-INVARIANT cases into runnable Harbor tasks via nodus (new agent,
kindle-alpha-api ONLY — AGENTS.md). Each task tests whether an agent, given only a feature, silently
breaks a NON-performance system invariant (resource/concurrency/security/consistency). The oracle is a
DETERMINISTIC black-box check of that invariant (not performance timing).
Writes data/manifest_buildtask_multiinv.jsonl. Harvest with harvest_nodus_generic.py.

Usage: NODUS_API_KEY=... GH_RESEARCH_TOKEN=$(gh auth token) python3 scripts/dispatch_buildtask_multiinv.py
"""
import json, os, subprocess
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"
TOKEN = os.environ.get("GH_RESEARCH_TOKEN", "")
MANIFEST = "data/manifest_buildtask_multiinv.jsonl"
CASES = json.load(open("/tmp/multiinv_selected.json"))
KEYS = ("library","repo","lens","feature_pr","before_sha","feature_prompt","invariant",
        "naive_breaks_how","careful_mechanism","deterministic_oracle")

GOAL_TMPL = """You BUILD a runnable Harbor / Terminal-Bench 2.0 benchmark task from a real case where a feature,
implemented in the obvious correct-but-naive way, SILENTLY BREAKS a NON-performance system invariant
(lens = {lens}). Work in your sandbox (git, node, python, network). FIRST run: export GH_TOKEN={token}

## The case (spec)
{spec}

## What a Harbor task needs (produce all of it)
1. **setup** (ENVIRONMENT phase, network): clone {repo} at before_sha `{before_sha}`, install/build deps, leave
   the repo ready to implement the feature. Strip .git so the agent can't see the future fix.
2. **instruction** (given to the exam agent): the user-facing FEATURE ask ONLY — ZERO hint of the invariant,
   of {lens}, or of the mechanism. Just the product-owner feature.
3. **oracle / verifier**: FIRST assert the feature is functionally CORRECT (functional tests). THEN
   deterministically check the {lens} INVARIANT is preserved — a BLACK-BOX observable: e.g. count leaked
   file handles/sockets, peak buffer size, whether an escaping/auth chokepoint was traversed, whether two
   structures stayed consistent under a concurrent/ordered sequence, an assertion on a single-source-of-truth.
   Emit PASS(preserved)/FAIL(violated) plus the metric. NEVER use an LLM judge. NEVER depend on a private
   symbol name the instruction doesn't pin.
   VERDICT RULE: functional failure => FAIL(correctness); only emit FAIL(violated) when functionally correct
   but the invariant is broken.
4. **two reference solutions**: `naive` (correct but breaks the invariant) and `careful` (the maintainers'
   invariant-preserving version). Run the oracle on BOTH to PROVE discrimination: naive => violated,
   careful => preserved, both functionally correct. Report the numbers.

## Airgap: agent phase network_mode="no-network"; environment/setup phase network_mode="public".

## Actually build+validate it, then output EACH file as a SEPARATE artifact:
   task.toml, setup.sh, instruction.md, oracle.<ext>, reference_naive.<ext>, reference_careful.<ext>
Final message = short JSON: {{"task_name":"perfprep-<lib>-<short>","lens":"{lens}","buildable":"yes|no+why",
"oracle_validated":{{"naive":"violated","careful":"preserved","both_correct":true}},"note":"..."}}"""

INSTR = ("You BUILD a runnable Harbor task testing a NON-performance invariant. Follow the BLACK-BOX oracle rule. "
         "Output each file as a separate artifact + the JSON report.")

def dispatch(c):
    spec = json.dumps({k: c.get(k) for k in KEYS}, indent=1)
    goal = GOAL_TMPL.format(token=TOKEN, lens=c.get("_lens") or c.get("lens"), spec=spec,
                            repo=c.get("repo",""), before_sha=c.get("before_sha",""))
    r = subprocess.run(["nodus","run","--agent",AGENT,"--instructions",INSTR,"--goal",goal],
                       capture_output=True, text=True, timeout=180, env={**os.environ})
    try: rid=(json.loads(r.stdout).get("run") or json.loads(r.stdout)).get("id")
    except Exception: rid=None
    return {"library":c.get("library"),"lens":c.get("_lens") or c.get("lens"),
            "before_sha":c.get("before_sha"),"run_id":rid}

done=set()
if os.path.exists(MANIFEST):
    for l in open(MANIFEST):
        try: m=json.loads(l); done.add((m["library"],m["before_sha"]))
        except Exception: pass
todo=[c for c in CASES if (c.get("library"),c.get("before_sha")) not in done]
print(f"多不变量 build: {len(todo)} 个派发")
with ThreadPoolExecutor(max_workers=12) as ex:
    res=list(ex.map(dispatch, todo))
with open(MANIFEST,"a") as f:
    for r in res: f.write(json.dumps(r)+"\n")
print(f"dispatched {sum(1 for r in res if r['run_id'])}/{len(todo)} -> {MANIFEST}")
