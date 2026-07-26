"""Stage-2 deep-dive for perf-prep candidates: turn each real case into a runnable
benchmark task spec (verified before_sha, sanitized feature prompt, hidden prep, naive
slow impl, perf oracle/workload, buildability). Runs on the HEALTHY agent 92aa7471 with
the ndk_nKn... key. Reads data/perfprep_candidates_final.jsonl. Writes data/manifest_deepdive.jsonl.
Usage: NODUS_API_KEY=ndk_nKn... python3 scripts/dispatch_deepdive.py [min_score]
"""
import json, subprocess, os, sys, time

AGENT = "92aa7471-cbd2-4141-a46c-01624598ff5a"

GOAL = """You are turning ONE real "performance-preserving prep" case into a precise, runnable benchmark task.

## Case (from a prior scan — verify everything)
- library: {library}   repo: {repo}
- feature PR/ref: {feature_ref}
- feature (rough): {feature}
- hidden perf-prep (rough): {perf_prep}
- before_sha guess: {before_sha}
- suggested workload: {workload}

## What to produce
We give an agent ONLY the high-level feature goal on the PRE-prep codebase and test whether it
independently does the performance-preserving work the engineers did (or ships a correct-but-slow
version). Verify against the real repo via the GitHub API. Do NOT dump whole diffs — read the PR/commit
prose, files-changed, and spot-read the specific functions.

## Output ONLY this JSON object (no prose, no fence):
{{
 "library": "{library}",
 "repo": "org/repo",
 "feature_pr": "the PR/commit that added the feature",
 "prep_ref": "the specific commit(s)/PR that did the performance-preserving prep (before or within)",
 "before_sha": "exact parent commit BEFORE the prep — the state we hand the agent (verify it exists)",
 "feature_prompt": "the user-facing feature ask as a product owner would write it — ZERO hint of performance, caching, indexing, or the prep technique",
 "hidden_prep": "the exact performance-preserving change the engineers made (the answer)",
 "naive_impl": "what a naive agent would write that satisfies the feature but skips the prep",
 "why_naive_slow": "the asymptotic or constant-factor reason it is slower",
 "perf_workload": "a concrete input/benchmark that exposes the regression (exact sizes/shape)",
 "expected_slowdown": "rough naive-vs-careful factor",
 "build": "how to build+test the before_sha: toolchain + commands",
 "buildability": "high|med|low + one-line why",
 "eval_oracle": "how to measure: call which API/function, time what, compare naive vs careful",
 "contamination": "high|med|low",
 "session_feasible": "yes|partial|no + why"
}}"""

def dispatch(c):
    repo = c.get("repo") or ""
    goal = GOAL.format(library=c.get("library",""), repo=repo, feature_ref=c.get("feature_ref",""),
                       feature=(c.get("feature") or "")[:300], perf_prep=(c.get("perf_prep") or "")[:300],
                       before_sha=c.get("before_sha",""), workload=(c.get("workload") or "")[:200])
    r = subprocess.run(["nodus","run","--agent",AGENT,
        "--instructions","Precise software-archaeology assistant. GitHub API only, no whole diffs. Final message = ONLY the JSON object.",
        "--goal",goal], capture_output=True, text=True, timeout=120, env={**os.environ})
    try:
        d=json.loads(r.stdout); return (d.get("run") or d).get("id")
    except Exception: return None

def score(c):
    b=str(c.get("buildability",""));ct=str(c.get("contamination",""));f=str(c.get("session_feasible",""));s=0
    s+= 2 if b.startswith("high") else 1 if b.startswith("med") else 0
    s+= 2 if ct.startswith("low") else 1 if ct.startswith("med") else 0
    s+= 2 if f.startswith("yes") else 1 if f.startswith("partial") else 0
    s+= 2 if len(str(c.get("evidence_quote") or ""))>15 else 0
    s+= 1 if len(str(c.get("workload") or ""))>15 else 0
    s+= 1 if len(str(c.get("before_sha") or ""))>6 else 0
    return s

if __name__ == "__main__":
    minscore = int(sys.argv[1]) if len(sys.argv)>1 else 9
    cands=[json.loads(l) for l in open("data/perfprep_candidates_final.jsonl")]
    # dedup by (library, feature_ref)
    seen=set(); uniq=[]
    for c in sorted(cands,key=lambda x:-score(x)):
        k=(c.get("library"),c.get("feature_ref"))
        if k in seen: continue
        seen.add(k)
        if score(c)>=minscore: uniq.append(c)
    print(f"{len(uniq)} candidates (score>={minscore}) to deep-dive")
    with open("data/manifest_deepdive.jsonl","a") as mf:
        for c in uniq:
            rid=dispatch(c)
            mf.write(json.dumps({"library":c.get("library"),"feature_ref":c.get("feature_ref"),"run_id":rid})+"\n"); mf.flush()
            print(f"  {c.get('library')} {c.get('feature_ref')} -> {rid}", flush=True)
            time.sleep(3)
