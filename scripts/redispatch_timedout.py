"""Re-dispatch the timed_out runs from the first two dimensions (perfprep_final breadth mining +
deepdive spec-building) onto the single HEALTHY agent 92aa7471 (maxConcurrency=30 → <=30 concurrent).
Reuses the original GOAL templates. Reads data/_timedout_{perfprep_final,deepdive}.json +
data/perfprep_candidates_final.jsonl. Writes data/manifest_redispatch.jsonl.
Usage: python3 scripts/redispatch_timedout.py
"""
import json, subprocess, os, time, importlib.util

AGENT = "92aa7471-cbd2-4141-a46c-01624598ff5a"

def load(path):
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3], path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

pf = load("scripts/dispatch_perfprep_batch.py")   # module-level GOAL, __main__-guarded
dd = load("scripts/dispatch_deepdive.py")

def run(goal, instr):
    r = subprocess.run(["nodus", "run", "--agent", AGENT, "--instructions", instr, "--goal", goal],
                       capture_output=True, text=True, timeout=120, env={**os.environ})
    try:
        d = json.loads(r.stdout); return (d.get("run") or d).get("id")
    except Exception:
        return None

PF_INSTR = "Precise software-archaeology assistant. GitHub API only, no whole diffs, no clone. Final message = ONLY the JSON array."
DD_INSTR = "Precise software-archaeology assistant. GitHub API only, no whole diffs. Final message = ONLY the JSON object."

def match_candidate(entry, cands):
    lib = entry.get("library"); fref = (entry.get("feature_ref") or "").split("/")[0]
    same = [c for c in cands if c.get("library") == lib]
    for c in same:
        if c.get("feature_ref") == fref: return c
    for c in same:  # fallback: before_sha appears in the stored ref
        bs = str(c.get("before_sha") or "")
        if len(bs) > 6 and bs in (entry.get("feature_ref") or ""): return c
    return same[0] if same else None

if __name__ == "__main__":
    cands = [json.loads(l) for l in open("data/perfprep_candidates_final.jsonl")]
    pf_to = json.load(open("data/_timedout_perfprep_final.json"))
    dd_to = json.load(open("data/_timedout_deepdive.json"))

    jobs = []
    for e in pf_to:  # breadth: re-research the lib group
        libs = e["libs"]
        jobs.append(("perfprep", {"libs": libs},
                     pf.GOAL.format(n=len(libs), libs=", ".join(libs)), PF_INSTR))
    for e in dd_to:  # depth: re-build the spec from the matched candidate
        c = match_candidate(e, cands)
        if not c:
            print("  deepdive NO-MATCH", e.get("library"), e.get("feature_ref")); continue
        goal = dd.GOAL.format(library=c.get("library",""), repo=c.get("repo","") or "",
                              feature_ref=c.get("feature_ref",""), feature=(c.get("feature") or "")[:300],
                              perf_prep=(c.get("perf_prep") or "")[:300], before_sha=c.get("before_sha",""),
                              workload=(c.get("workload") or "")[:200])
        jobs.append(("deepdive", {"library": c.get("library"), "feature_ref": c.get("feature_ref")}, goal, DD_INSTR))

    print(f"re-dispatching {len(jobs)} jobs on agent {AGENT[:8]} (maxConcurrency=30)")
    with open("data/manifest_redispatch.jsonl", "a") as mf:
        for i, (kind, meta, goal, instr) in enumerate(jobs):
            rid = run(goal, instr)
            mf.write(json.dumps({"kind": kind, **meta, "run_id": rid}) + "\n"); mf.flush()
            print(f"#{i:2} {kind:8} {str(meta)[:50]} -> {rid}", flush=True)
            time.sleep(2)   # stagger dispatch calls; concurrency capped by agent maxConcurrency
