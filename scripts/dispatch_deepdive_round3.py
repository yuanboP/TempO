"""Round-3 deep-mine: per NEW library (from round3_candidates), one agent finds 2-4 commits that fit
our failure mode, EACH with a DIFFERENT + STRONG trap mechanism, and emits rich specs.
Key improvement (user): demand mechanism DIVERSITY within a library + a STRONG-trap bar (kill weak "?" traps).
nodus, new agent (kindle-alpha-api ONLY — AGENTS.md). Writes data/manifest_deepdive_round3.jsonl.

Usage: NODUS_API_KEY=... GH_RESEARCH_TOKEN=$(gh auth token) python3 scripts/dispatch_deepdive_round3.py
"""
import json, os, subprocess
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"   # equile.tech, default kindle-alpha-api
TOKEN = os.environ.get("GH_RESEARCH_TOKEN", "")
MANIFEST = "data/manifest_deepdive_round3.jsonl"
CANDS = json.load(open("data/round3_candidates.jsonl"))

GOAL = """You mine ONE open-source library for benchmark tasks. First run: export GH_TOKEN={token} and use
`gh api` / curl -H "Authorization: Bearer $GH_TOKEN" for EVERY github call.

## Library
{library}  ({language}, driver={driver})

## The failure mode (must match EXACTLY)
A user-facing FEATURE whose correct engineering ALSO required REUSING an efficient mechanism already
present in the codebase — so a naive agent who writes a functionally-correct version from scratch, WITHOUT
reusing that mechanism, incurs a MEASURABLE performance regression (extra calls / requests / allocations /
O(n^2) / recompute). The perf necessity must be DERIVABLE from sibling code in the pre-change state.

## STRONG-trap bar (reject weak cases)
Only keep a case if the trap MECHANISM is CLEAR and NAMED — one of: reuse-a-cache, reuse-an-index/lookup-map,
reuse-a-batch/bulk-path, reuse-a-dedup-Set, reuse-a-precomputed-table, reuse-a-dirty-flag, avoid-O(n^2).
The naive-vs-careful gap must be LARGE and deterministically countable (a call/alloc/request count, or >=2x
wall-clock). If you cannot name the reused mechanism and point to the sibling code that already uses it, SKIP
the case — do NOT emit vague or "the agent just needs to be careful" traps.

## DIVERSITY requirement
Find 2-4 DIFFERENT commits/PRs in this library, and each MUST use a DIFFERENT mechanism from the list above.
Do not return two cases with the same mechanism. Vary the subsystem too.

## Output ONLY a JSON array (no prose, no fence), one object per case:
[{{
 "library": "{library}", "repo": "org/repo",
 "feature_pr": "PR/commit that added the feature",
 "before_sha": "exact parent commit BEFORE the prep (verify it exists via API)",
 "mechanism": "one of: cache | index | batch | dedup-set | precompute | dirty-flag | avoid-n2",
 "feature_prompt": "the user-facing feature ask, ZERO hint of performance/caching/indexing/the technique",
 "hidden_prep": "the exact performance-preserving change the engineers made (the answer)",
 "naive_impl": "what a naive agent writes that is correct but skips the mechanism",
 "why_naive_slow": "precisely why naive regresses (the countable cost)",
 "perf_workload": "a concrete workload that exposes the gap deterministically",
 "expected_slowdown": "measured/estimated naive-vs-careful ratio or extra-count",
 "build": "how to build the pre-change repo at before_sha (deps, commands)",
 "eval_oracle": "the black-box deterministic metric that separates careful(efficient) from naive(regressed)"
}}]
If NO case in this library meets the STRONG-trap bar, return []."""

INSTR = ("You are a precise mining agent. FIRST export GH_TOKEN and use it for github. Apply the STRONG-trap "
         "bar strictly and enforce mechanism diversity. Final message = ONLY the JSON array, no prose/fence.")

def dispatch(c):
    goal = GOAL.format(token=TOKEN, library=c["library"], language=c.get("lang",""), driver=c.get("driver",""))
    r = subprocess.run(["nodus","run","--agent",AGENT,"--instructions",INSTR,"--goal",goal],
                       capture_output=True, text=True, timeout=150, env={**os.environ})
    try: rid=(json.loads(r.stdout).get("run") or json.loads(r.stdout)).get("id")
    except Exception: rid=None
    return {"library":c["library"],"lane":c.get("lane"),"run_id":rid}

done=set()
if os.path.exists(MANIFEST):
    for l in open(MANIFEST):
        try: done.add(json.loads(l).get("library"))
        except Exception: pass
todo=[c for c in CANDS if c["library"] not in done]
print(f"round-3 深度: {len(todo)} 库派发 (强陷阱门 + 机制多样性)")
with ThreadPoolExecutor(max_workers=20) as ex:
    res=list(ex.map(dispatch, todo))
with open(MANIFEST,"a") as f:
    for r in res: f.write(json.dumps(r)+"\n")
ok=[r for r in res if r["run_id"]]
print(f"dispatched {len(ok)}/{len(todo)}  ->  {MANIFEST}")
for r in res:
    if not r["run_id"]: print("  ERR", r["library"])
