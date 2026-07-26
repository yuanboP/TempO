"""Batch perf-prep mining over the 147 buildable libhunt candidate libraries (high+med build).
Each Nodus run researches 3 libraries with the perf-prep-before-feature lens (feature that
engineers preceded/bundled with performance-preserving work; hide the prep, give the big goal).
~49 runs, 3 libs each, serial-spaced across 2 agents. Writes data/manifest_perfprep_batch.jsonl.
"""
import json, subprocess, sys, time

AGENTS = ["76b5724d-d2fc-4964-aca7-4b5b7d6ba4d4", "df9b51bb-dacf-43d5-80b6-45bad1eeb635"]

GOAL = """You are mining git history for a benchmark. Research these {n} libraries: {libs}.

For EACH library, find cases where a user-facing FEATURE was added, AND — to keep that feature from
slowing things down — the engineers did PERFORMANCE-PRESERVING work (added caching / an index /
precompute / batching / restructured to avoid O(n^2) or repeated re-parse/reload), EITHER in small
commits BEFORE the feature landed, OR bundled inside the feature PR. The key: a NAIVE implementation
of the same feature (skipping that prep) would be correct but measurably SLOWER, and an agent given
only the high-level feature goal might well skip it and never notice.

Use the GitHub REST API (find each repo yourself): read PR titles/bodies, commit messages, linked
issues, files-changed. Do NOT dump whole diffs. Hunt commit/PR text for: prepare/prep/groundwork/
in preparation, avoid regression, keep it fast, before adding, cache/precompute/memoize/index/batch,
O(n)/O(n^2), performance. Aim for 1-3 candidates per library (skip a library if you find none).

Output ONLY a JSON array across all libraries, one object per candidate:
[{{"library":"name","repo":"org/repo","feature":"user-facing goal, NO perf hint","feature_ref":"PR#/sha","perf_prep":"the performance-preserving work (HIDDEN answer)","prep_refs":["PR#/sha"],"before_sha":"commit sha BEFORE the prep (or best guess)","naive_slowdown":"why naive is slower","workload":"concrete input/benchmark exposing the slowdown","evidence_quote":"short quote proving prep was perf-motivated","buildability":"high|med|low","contamination":"high|med|low","session_feasible":"yes|partial|no"}}]"""

def dispatch(libs, agent):
    goal = GOAL.format(n=len(libs), libs=", ".join(libs))
    r = subprocess.run(["nodus", "run", "--agent", agent,
        "--instructions", "Precise software-archaeology assistant. GitHub API only, no whole diffs, no clone. Final message = ONLY the JSON array.",
        "--goal", goal], capture_output=True, text=True, timeout=120)
    try:
        d = json.loads(r.stdout); return (d.get("run") or d).get("id")
    except Exception:
        return None

if __name__ == "__main__":
    todo = [json.loads(l) for l in open("data/perfprep_todo.jsonl")]
    todo = [t for t in todo if str(t.get("build", "")).lower() in ("high", "med", "medium")]
    names = [t["library"] for t in todo]
    chunk = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    groups = [names[i:i+chunk] for i in range(0, len(names), chunk)]
    print(f"{len(names)} libs -> {len(groups)} runs of {chunk}")
    with open("data/manifest_perfprep_batch.jsonl", "a") as mf:
        for i, g in enumerate(groups):
            rid = dispatch(g, AGENTS[i % len(AGENTS)])
            mf.write(json.dumps({"group": i, "libs": g, "run_id": rid}) + "\n"); mf.flush()
            print(f"#{i} {g} -> {rid}", flush=True)
            if i < len(groups) - 1: time.sleep(8)
