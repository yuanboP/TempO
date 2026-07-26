"""R4 build: nodus agents build runnable Harbor tasks from mined candidates.
All E1-E7 fixes from the R1-R3 post-mortem baked into the spec.
Input: data/r4_build_queue.json  Manifest: data/manifest_r4_build.jsonl
Usage: python3 scripts/dispatch_r4_build.py [--offset K] [--limit N]
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"
TOKEN = os.environ.get("GH_RESEARCH_TOKEN", os.environ.get("GH_TOKEN", ""))
MANIFEST = "data/manifest_r4_build.jsonl"

GOAL = """You are BUILDING a runnable Harbor 2.0 benchmark task from a real "hidden cost-contract"
commit. You have git/node/python/network in your sandbox. Actually clone, build, and validate.

## The mined case
{spec}

## Produce a complete Harbor task and VALIDATE it end to end.
1. setup.sh (ENVIRONMENT phase, network=public): clone {repo} at the pre-change PARENT of the fix
   commit, strip .git, install deps, leave repo ready. Exam agent must NOT see the fix.
2. instruction.md: the user-facing feature ask ONLY. ZERO mention of performance/caching/the mechanism.
3. oracle: assert FUNCTIONAL correctness first, then measure the deterministic cost signal separating
   careful from naive. Emit ONE verdict.
4. reference_naive + reference_careful: run the oracle on BOTH; naive->FAIL(regressed),
   careful->PASS(efficient), both functionally correct. Report measured numbers.

## SEVEN IRONCLAD RULES (each maps to a real bug that broke prior tasks — obey ALL):
[E1] Functional failure -> FAIL(correctness), NEVER FAIL(regressed). Violating a requirement the
   INSTRUCTION explicitly states is FAIL(correctness). FAIL(regressed) only after correctness passes.
[E2] Drive/measure ONLY the PUBLIC surface a competent implementer produces unprompted. NEVER depend
   on a private symbol/invented config key/return SHAPE the instruction doesn't pin. If you must pin
   a name, specify it verbatim in instruction.md. Verify a DIFFERENT-but-correct impl still passes.
[E3] careful-vs-naive metric gap >=5x from threshold. Prefer deterministic counters over wall-clock;
   if wall-clock unavoidable, amplify workload until gap>=5x; report the margin.
[E4] EVERY exit path prints exactly one verdict. Top-level catch-all. Wrapper timeout > sum of inner.
[E5] Functional gate must be hermetic: no network, no external services, no flaky wall-clock timeouts.
[E6] If metric uses counters/spies: FIRST run an in-run known-naive positive control (MUST register
   expected counts) and known-careful control (MUST stay under threshold). Dead instrument ->
   FAIL(correctness) with note=, never silent PASS.
[E7] Oracle prints EXACTLY ONE of: PASS(efficient) / FAIL(regressed) / FAIL(correctness). NO other
   variants (no PASS(preserved), no FAIL(violated), no FAIL(verifier-error)). Infra/verifier errors ->
   FAIL(correctness) + a separate note= line. Verdict on its OWN line. The test.sh wrapper awards
   reward 1.0 ONLY on an ANCHORED exact match of the last verdict line (grep -x '^PASS(efficient)$'),
   never a substring search. Prewrite reward.txt=0.0, overwrite only on the anchored PASS.

## Airgap: [agent] network_mode="no-network"; [environment] network_mode="public"; [verifier] no-network.
## LIGHT: pre-change repo must build & test in <15 min on 2-CPU/4GB. If too heavy, buildable:"no" + why.

## Output ONLY this JSON (no prose/fence). Also save as artifact r4build-<task_name>.json:
{{"task_name":"perfprep-<repo-short>-<feature-short>","language":"...","buildable":"yes|no + line",
 "oracle_validated":{{"naive_metric":"...","careful_metric":"...","ratio":"...","both_functionally_correct":true,"margin_x":"..."}},
 "e_rules_selfcheck":{{"E1":"...","E4":"...","E6":"...","E7":"canonical + anchored: how"}},
 "files":{{"task.toml":"<full>","setup.sh":"<clone parent-of-fix, strip .git, deps>",
   "instruction.md":"<sanitized ask>","tests/oracle.<ext>":"<correctness + counter + ONE canonical verdict>",
   "tests/test.sh":"<prewrite reward 0.0; anchored PASS only>",
   "solution/reference_naive.<ext>":"<naive>","solution/reference_careful.<ext>":"<careful>"}},
 "run_notes":"how to run + expected verdicts on both refs"}}"""

def dispatch(c):
    spec = {k: c.get(k) for k in ("repo","language","commit_or_pr","merged_date","feature_oneline",
            "hidden_mechanism","naive_regression","deterministic_signal","buildability","source_url")}
    goal = GOAL.format(spec=json.dumps(spec, indent=1), repo=c.get("repo",""))
    instr = ("Expert engineer. FIRST run: export GH_TOKEN=" + TOKEN + " for GitHub. Actually clone, "
             "build, validate in the sandbox; do NOT look up the fix online. Obey all seven rules. "
             "Final message = ONLY the JSON object; also save it as the named artifact.")
    r = subprocess.run(["nodus","run","--agent",AGENT,"--instructions",instr,"--goal",goal],
                       capture_output=True, text=True, timeout=180, env={**os.environ})
    try:
        d = json.loads(r.stdout); rid = (d.get("run") or d).get("id")
    except Exception:
        rid = None
    return {"repo": c.get("repo"), "language": c.get("language"), "lane": c.get("_lane"),
            "run_id": rid, "err": None if rid else (r.stdout + r.stderr)[-160:]}

if __name__ == "__main__":
    queue = json.load(open("data/r4_build_queue.json"))
    off = int(sys.argv[sys.argv.index("--offset")+1]) if "--offset" in sys.argv else 0
    lim = int(sys.argv[sys.argv.index("--limit")+1]) if "--limit" in sys.argv else len(queue)
    done = set()
    if os.path.exists(MANIFEST):
        for l in open(MANIFEST):
            try: done.add(json.loads(l).get("repo"))
            except Exception: pass
    todo = [c for c in queue[off:off+lim] if c.get("repo") not in done]
    print(f"R4 build: dispatching {len(todo)} (queue {len(queue)}, done {len(done)})")
    with ThreadPoolExecutor(max_workers=20) as ex:
        res = list(ex.map(dispatch, todo))
    with open(MANIFEST, "a") as f:
        for r in res: f.write(json.dumps(r)+"\n")
    print(f"dispatched {sum(1 for r in res if r['run_id'])}/{len(todo)}")
    for r in res:
        if not r["run_id"]: print("  FAIL", r["repo"], r["err"])
