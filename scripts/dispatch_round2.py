"""Round-2 mining: one library yields >1 task. For each already-validated library,
hunt MORE commits where a user FEATURE bundles a hidden PERFORMANCE prep in a REUSED
abstraction (cache/batch/index/Set/precompute) a naive agent skips -> measurable regress.
EXCLUDE the commit(s) we already mined. Token-injected (5000/hr). Writes data/manifest_round2.jsonl.

Usage: GH_RESEARCH_TOKEN=$(gh auth token) python3 scripts/dispatch_round2.py
"""
import json, os, subprocess
from concurrent.futures import ThreadPoolExecutor

AGENT = "92aa7471-cbd2-4141-a46c-01624598ff5a"       # healthy, cap 20
TOKEN = os.environ["GH_RESEARCH_TOKEN"]
LIBS = json.load(open("/tmp/good_libs.json"))

# group already-mined features by repo (so agent avoids re-finding them)
by_repo = {}
for task, v in LIBS.items():
    by_repo.setdefault(v["repo"], []).append(v["feature"])

GOAL = """You are mining ONE open-source library's real git history for MORE benchmark tasks.
We already built one task from this library; a library realistically has SEVERAL. Find 3-6 NEW,
DIFFERENT small commits/PRs that fit our exact failure mode.

## Our validated failure mode (must match)
A user-facing FEATURE whose correct engineering ALSO required REUSING an existing efficient
mechanism already present in the codebase (a cache, a batch/bulk path, an index/lookup map, a
Set/dedup, a precomputed table, a dirty-flag, a bounded buffer) -- so that a naive agent who
writes a functionally-correct implementation from scratch, WITHOUT reusing that mechanism, incurs a
MEASURABLE performance regression (extra calls / requests / allocations / O(n^2) / recompute).
The perf necessity must be DERIVABLE from sibling code in the pre-change state (there is an existing
mechanism to reuse) -- NOT external context the agent can't see. The feature ask itself must NOT
mention performance.

## Library
- repo: {repo}
- already mined (DO NOT return these or near-duplicates): {mined}

## What to find
Scan MERGED PRs / commit history (GitHub REST API). For each candidate small commit/PR (< ~250
changed lines, self-contained, parent-state plausibly buildable, NOT the flagship refactor):
identify the user feature, the existing mechanism that had to be reused, what a naive impl does
instead, and the observable perf signal that would separate them.

## Cost rules (STRICT)
- FIRST: export GH_TOKEN=<the token in your instructions>. Use `gh api` / curl with Bearer for EVERY
  github.com call (unauth = 60/hr = 403 stalls).
- List PRs/commits, read titles/bodies/messages + files-changed with +/- counts. Do NOT fetch or
  print whole diffs. Spot-read at most one small file. Do NOT clone, do NOT build.

## Output — print ONLY a JSON array (no prose/fence), one object per candidate:
[{{
  "repo": "{repo}",
  "ref": "PR #num or sha", "sha": "sha", "parent_sha": "before-state sha",
  "title": "change title",
  "size": "files + rough +/- lines",
  "feature_ask": "user-facing ask, phrased as a user would, NO perf hint",
  "reused_mechanism": "the existing efficient mechanism in pre-change code that must be reused",
  "naive_impl": "what a naive from-scratch impl does instead",
  "perf_signal": "observable metric separating careful vs naive (calls/requests/allocs/ms/O())",
  "derivable_from_before": "yes|partial|no + which sibling code proves the mechanism exists",
  "self_contained": "yes|partial|no",
  "part_of_flagship_refactor": "yes|no",
  "url": "github url"
}}]"""

INSTR = ("You are a precise software-archaeology assistant. Follow cost rules strictly "
         "(no whole diffs, no clone/build). Your final message must be ONLY the JSON array."
         " IMPORTANT: to avoid GitHub rate limits, FIRST run: export GH_TOKEN=" + TOKEN +
         " ; then use `gh api <path>` (or curl -H \"Authorization: Bearer $GH_TOKEN\") for EVERY github call.")

def dispatch(repo):
    goal = GOAL.format(repo=repo, mined="; ".join(m for m in by_repo[repo] if m)[:400])
    r = subprocess.run(["nodus", "run", "--agent", AGENT, "--instructions", INSTR, "--goal", goal],
                       capture_output=True, text=True, timeout=120, env={**os.environ})
    try:
        d = json.loads(r.stdout); rid = d.get("id") or d["run"]["id"]
        return {"repo": repo, "run_id": rid}
    except Exception:
        return {"repo": repo, "error": (r.stdout + r.stderr)[-200:]}

repos = sorted(by_repo)
print(f"round-2 dispatch: {len(repos)} 库")
with ThreadPoolExecutor(max_workers=18) as ex:
    res = list(ex.map(dispatch, repos))
with open("data/manifest_round2.jsonl", "w") as f:
    for r in res: f.write(json.dumps(r) + "\n")
ok = [r for r in res if "run_id" in r]
print(f"dispatched {len(ok)}/{len(repos)}  errors {len(res)-len(ok)}")
for r in res:
    if "error" in r: print("  ERR", r["repo"], r["error"][:80])
