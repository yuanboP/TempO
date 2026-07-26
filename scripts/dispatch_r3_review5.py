"""R3 second-round review: 5 nodus agents, each re-verifies ~10 keep+strong cases against the REAL repo
AND against our EXISTING task inventory (dedup + quality bar). Only KEEP-confirmed cases proceed to build.
nodus, new agent (kindle-alpha-api ONLY — AGENTS.md). Writes data/manifest_r3_review5.jsonl.

Usage: NODUS_API_KEY=... GH_RESEARCH_TOKEN=$(gh auth token) python3 scripts/dispatch_r3_review5.py
"""
import json, os, subprocess
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"
TOKEN = os.environ.get("GH_RESEARCH_TOKEN", "")
MANIFEST = "data/manifest_r3_review5.jsonl"
INV = json.load(open("/tmp/existing_inventory.json"))
EXISTING = ", ".join(INV["existing_tasks"])

CASE_KEYS = ("library","repo","feature_pr","before_sha","mechanism","feature_prompt","hidden_prep",
             "naive_impl","why_naive_slow","expected_slowdown","eval_oracle")

def goal(group):
    cases_txt = json.dumps([{k:c.get(k) for k in CASE_KEYS} for c in group], indent=1)
    return ("You are the SECOND-ROUND reviewer for a batch of candidate benchmark cases. First run: export GH_TOKEN="
            + TOKEN + " and use `gh api`/curl for every github call.\n\n"
            "## Our EXISTING task library (do NOT approve duplicates / near-duplicates of these)\n" + EXISTING + "\n\n"
            "## Candidate cases to review (verify EACH against the REAL repo)\n" + cases_txt + "\n\n"
            "## For EACH case, verify STRICTLY (be adversarial — default to DROP on any doubt):\n"
            "1. feature_pr and before_sha exist (verify via API).\n"
            "2. The mechanism ACTUALLY exists in sibling code at before_sha — cite the exact file:function. If not → DROP.\n"
            "3. A naive-but-correct impl would MEASURABLY regress (name the countable cost: extra calls/allocs/requests "
            "or O(n^2)); careful reuses/builds the mechanism. If the gap is small/ambiguous → DROP.\n"
            "4. NOT a duplicate or near-duplicate of an existing task above (same library + same mechanism + same "
            "subsystem = duplicate → DROP).\n"
            "5. Buildable: the pre-change repo can plausibly be cloned+built today (deps available). If clearly not → DROP.\n\n"
            "## Output ONLY a JSON array, one object per case:\n"
            '[{"library":"...","before_sha":"...","verdict":"BUILD|DROP","trap_strength":"strong|medium|weak",'
            '"mechanism_confirmed":true,"sibling_evidence":"file:func","duplicate_of":"none|<existing task>",'
            '"gap":"the countable naive-vs-careful difference","reason":"short"}]')

def dispatch(idx):
    group = json.load(open(f"/tmp/r3_review_group{idx}.json"))
    instr = ("You adversarially re-review candidate benchmark cases against real repos and our existing library. "
             "Only approve strong, non-duplicate, buildable cases. Final message = ONLY the JSON array, no prose/fence.")
    r = subprocess.run(["nodus","run","--agent",AGENT,"--instructions",instr,"--goal",goal(group)],
                       capture_output=True, text=True, timeout=180, env={**os.environ})
    try: rid=(json.loads(r.stdout).get("run") or json.loads(r.stdout)).get("id")
    except Exception: rid=None
    return {"group":idx,"n":len(group),"run_id":rid}

done=set()
if os.path.exists(MANIFEST):
    for l in open(MANIFEST):
        try: done.add(json.loads(l).get("group"))
        except Exception: pass
todo=[i for i in range(5) if i not in done]
print(f"R3 复审: {len(todo)} 组 (5 agent, 各 ~10 案)")
with ThreadPoolExecutor(max_workers=5) as ex:
    res=list(ex.map(dispatch, todo))
with open(MANIFEST,"a") as f:
    for r in res: f.write(json.dumps(r)+"\n")
print(f"dispatched {sum(1 for r in res if r['run_id'])}/{len(todo)} -> {MANIFEST}")
