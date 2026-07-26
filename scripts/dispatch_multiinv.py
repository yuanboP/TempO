"""R3 re-mine, MULTI-INVARIANT: fan out many nodus agents, each mining one (domain x invariant-lens)
cell for real commits where a feature — implemented CORRECTLY — silently DEGRADES a system property.
Performance is ONE lens; we also mine resource-bounds, consistency, concurrency, security.
This generalizes the thesis beyond performance rot (Implicit Invariant Maintenance under Evolution).
nodus, new agent (kindle-alpha-api ONLY — AGENTS.md). Writes data/manifest_multiinv.jsonl.

Usage: NODUS_API_KEY=... GH_RESEARCH_TOKEN=$(gh auth token) python3 scripts/dispatch_multiinv.py
"""
import json, os, subprocess
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"
TOKEN = os.environ.get("GH_RESEARCH_TOKEN", "")
MANIFEST = "data/manifest_multiinv.jsonl"
EXCLUDE = ", ".join(json.load(open("/tmp/mined_all.json")))

# The 5 invariant lenses — what property a correct-but-naive feature silently breaks.
LENSES = {
 "performance": ("a runtime PERFORMANCE property (extra calls/allocations/requests, O(n^2), recompute, "
                 "re-materialize) because the naive feature does not reuse/build the efficient mechanism "
                 "(cache/index/batch/dedup-set/precompute) the codebase relies on"),
 "resource-bounds": ("a RESOURCE bound (leaks a connection/file handle/socket; unbounded memory or buffer "
                     "growth; exhausts a pool) because the naive feature does not reuse the codebase's "
                     "pooling/cleanup/bounded-buffer mechanism"),
 "consistency": ("a CONSISTENCY / atomicity guarantee (partial write, lost update, stale cache, broken "
                 "invariant across two structures) because the naive feature updates state outside the "
                 "codebase's existing transaction/dirty-flag/single-source-of-truth mechanism"),
 "concurrency": ("a CONCURRENCY-safety property (race, missing lock, double-free, use-after-free) because "
                 "the naive feature touches shared state without reusing the codebase's existing "
                 "locking/refcount/ownership discipline"),
 "security": ("a SECURITY property (missing auth/permission check, unescaped/injected input, bypassed "
              "validation) because the naive feature adds a path that skips the codebase's existing "
              "auth/escaping/validation chokepoint"),
}
DOMAINS = ["web-backend framework","frontend/UI framework","database/KV engine","data-processing/query engine",
           "language runtime/compiler","networking/proxy/RPC","message queue/streaming","ORM/query builder",
           "http client/server library","serialization/parsing library","cache/session store","auth/crypto library"]

GOAL_TMPL = """You are mining open-source git history for benchmark tasks. First run: export GH_TOKEN={token} and use
`gh api`/curl for every github call.

## Domain to search
{domain}

## The failure mode (invariant lens = {lens})
Find real merged PRs/commits where adding a USER-FACING FEATURE, if implemented in the obvious correct-but-naive
way, would silently DEGRADE {desc}. The maintainers' actual fix preserved the property by using/creating the
right mechanism; a naive agent that only satisfies the functional spec would break it. The property must be
DETERMINISTICALLY OBSERVABLE (a countable metric, a leaked handle count, an assertion of an invariant, a
missing check) — NOT subjective.

## STRONG-trap bar
Keep a case ONLY if: (a) the feature is a plausible product-owner ask with ZERO hint of the property; (b) the
naive-vs-careful difference is LARGE and deterministically checkable; (c) the mechanism to preserve the property
is derivable from sibling code in the pre-change state. If unsure, SKIP.

## EXCLUDE already-mined libraries
{exclude}

## Find 2-4 DIFFERENT libraries/commits in this domain+lens. Output ONLY a JSON array (no prose/fence):
[{{
 "library":"name","repo":"org/repo","lens":"{lens}",
 "feature_pr":"PR/commit that added the feature",
 "before_sha":"exact parent commit BEFORE the fix (verify it exists)",
 "feature_prompt":"the user-facing ask, ZERO hint of the property",
 "invariant":"the system property that must be preserved (one sentence)",
 "naive_breaks_how":"exactly how a correct-but-naive impl silently breaks it (the countable signal)",
 "careful_mechanism":"what the maintainers reused/built to preserve it (cite sibling code)",
 "deterministic_oracle":"the black-box deterministic check that separates careful from naive"
}}]
If nothing in this domain+lens meets the STRONG-trap bar, return []."""

def dispatch(cell):
    domain, lens = cell
    goal = GOAL_TMPL.format(token=TOKEN, domain=domain, lens=lens, desc=LENSES[lens], exclude=EXCLUDE)
    instr = ("You are a precise mining agent. Export GH_TOKEN and use it for github. Apply the STRONG-trap bar "
             "strictly. Final message = ONLY the JSON array, no prose/fence.")
    r = subprocess.run(["nodus","run","--agent",AGENT,"--instructions",instr,"--goal",goal],
                       capture_output=True, text=True, timeout=150, env={**os.environ})
    try: rid=(json.loads(r.stdout).get("run") or json.loads(r.stdout)).get("id")
    except Exception: rid=None
    return {"domain":domain,"lens":lens,"run_id":rid}

# fan out: focus non-performance lenses on all domains; performance only on a few fresh domains (we have many already)
cells=[]
for lens in LENSES:
    doms = DOMAINS if lens!="performance" else DOMAINS[:4]
    for d in doms: cells.append((d,lens))

done=set()
if os.path.exists(MANIFEST):
    for l in open(MANIFEST):
        try: m=json.loads(l); done.add((m["domain"],m["lens"]))
        except Exception: pass
todo=[c for c in cells if c not in done]
print(f"多不变量挖矿: {len(todo)} 个 (domain x lens) 格子派发")
with ThreadPoolExecutor(max_workers=30) as ex:
    res=list(ex.map(dispatch, todo))
with open(MANIFEST,"a") as f:
    for r in res: f.write(json.dumps(r)+"\n")
print(f"dispatched {sum(1 for r in res if r['run_id'])}/{len(todo)} -> {MANIFEST}")
from collections import Counter
print("按 lens:", dict(Counter(c[1] for c in todo)))
