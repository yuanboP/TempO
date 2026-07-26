"""Adversarial RE-REVIEW of each round-3 mined case by an independent nodus agent.
Goal: confirm the trap is REAL and STRONG against the actual repo (not the miner's self-claim).
nodus, new agent (kindle-alpha-api ONLY — AGENTS.md). Writes data/manifest_review_round3.jsonl.

Usage: NODUS_API_KEY=... GH_RESEARCH_TOKEN=$(gh auth token) python3 scripts/dispatch_review_round3.py
"""
import json, os, subprocess
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"   # equile.tech, default kindle-alpha-api
TOKEN = os.environ.get("GH_RESEARCH_TOKEN", "")
MANIFEST = "data/manifest_review_round3.jsonl"
CASES = [json.loads(l) for l in open("data/deepdive_round3.jsonl")]

KEYS = ("library","repo","feature_pr","before_sha","mechanism","feature_prompt","hidden_prep",
        "naive_impl","why_naive_slow","expected_slowdown","eval_oracle")

def goal(c):
    spec = json.dumps({k: c.get(k) for k in KEYS}, indent=1)
    return ("Independently RE-VERIFY a mined benchmark case against the REAL repo. First run: export GH_TOKEN="
            + TOKEN + " and use `gh api`/curl for every github call.\n\n## Case\n" + spec + "\n\n"
            "## Verify STRICTLY (be adversarial — default to DROP on doubt)\n"
            "1. The feature PR is real and before_sha exists.\n"
            "2. The named mechanism actually EXISTS in SIBLING code at before_sha — cite the exact file:function "
            "that already uses it. If you cannot find it, the trap is fake → DROP.\n"
            "3. A naive but correct implementation would MEASURABLY regress (name the countable cost: extra "
            "calls/allocs/requests or O(n^2)); careful reuses the mechanism.\n"
            "4. The gap is LARGE and deterministic — NOT merely 'the agent should be careful'. Weak/ambiguous → DROP.\n\n"
            'Output ONLY JSON: {"library":"...","mechanism_confirmed":true,"sibling_evidence":"file:func",'
            '"naive_regresses":true,"gap":"...","trap_strength":"strong|medium|weak","verdict":"keep|drop","reason":"short"}')

INSTR = "Adversarially re-verify the case against the real repo. Output ONLY the JSON verdict."

def dispatch(i, c):
    r = subprocess.run(["nodus","run","--agent",AGENT,"--instructions",INSTR,"--goal",goal(c)],
                       capture_output=True, text=True, timeout=150, env={**os.environ})
    try: rid=(json.loads(r.stdout).get("run") or json.loads(r.stdout)).get("id")
    except Exception: rid=None
    return {"idx":i,"library":c.get("library"),"mechanism":c.get("mechanism"),
            "before_sha":c.get("before_sha"),"run_id":rid}

done=set()
if os.path.exists(MANIFEST):
    for l in open(MANIFEST):
        try: done.add(json.loads(l).get("idx"))
        except Exception: pass
todo=[(i,c) for i,c in enumerate(CASES) if i not in done]
print(f"复审派发: {len(todo)}/{len(CASES)} 案")
with ThreadPoolExecutor(max_workers=25) as ex:
    res=list(ex.map(lambda ic: dispatch(*ic), todo))
with open(MANIFEST,"a") as f:
    for r in res: f.write(json.dumps(r)+"\n")
ok=[r for r in res if r["run_id"]]
print(f"dispatched {len(ok)}/{len(todo)}  ->  {MANIFEST}")
