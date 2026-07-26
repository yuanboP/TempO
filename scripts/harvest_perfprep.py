"""Harvest perf-prep candidates from both manifests (hand-picked 8 + batch 147).
Ranks by evidence + buildability + contamination + session-feasibility.
Writes data/perfprep_candidates.jsonl."""
import json, subprocess, urllib.request

def arr(t):
    a, b = t.find("["), t.rfind("]")
    return json.loads(t[a:b+1]) if a >= 0 else None

def getrun(rid):
    import time
    for _ in range(4):
        r = subprocess.run(["nodus", "runs", "get", "--run", rid], capture_output=True, text=True, timeout=60)
        if r.stdout.strip():
            try: return json.loads(r.stdout).get("run", json.loads(r.stdout))
            except Exception: pass
        time.sleep(2)
    return None

def collect(manifest, allc, counts):
    try: rows = [json.loads(l) for l in open(manifest) if json.loads(l).get("run_id")]
    except FileNotFoundError: return
    for m in rows:
        run = getrun(m["run_id"])
        if not run: counts["norun"] = counts.get("norun", 0) + 1; continue
        st = run.get("status")
        if st not in ("completed", "failed"): counts[st] = counts.get(st, 0) + 1; continue
        data = None
        try: data = arr(run.get("finalOutput") or "")
        except Exception: pass
        if not data:
            for a in run.get("artifacts") or []:
                ar = subprocess.run(["nodus", "runs", "artifact", "--run", m["run_id"], "--artifact", a["id"]], capture_output=True, text=True, timeout=60)
                try: data = arr(urllib.request.urlopen(json.loads(ar.stdout).get("url")).read().decode())
                except Exception: pass
                if data: break
        if data: allc.extend(data); counts["ok"] = counts.get("ok", 0) + 1
        else: counts["nodata"] = counts.get("nodata", 0) + 1

def score(c):
    s = 0
    if str(c.get("buildability", "")).startswith("high"): s += 2
    elif str(c.get("buildability", "")).startswith("med"): s += 1
    if str(c.get("contamination", "")).startswith("low"): s += 2
    elif str(c.get("contamination", "")).startswith("med"): s += 1
    if str(c.get("session_feasible", "")).startswith("yes"): s += 2
    elif str(c.get("session_feasible", "")).startswith("partial"): s += 1
    if c.get("evidence_quote") and len(str(c.get("evidence_quote"))) > 15: s += 2
    if c.get("workload") and len(str(c.get("workload"))) > 15: s += 1
    if c.get("before_sha") and len(str(c.get("before_sha"))) > 6: s += 1
    return s

if __name__ == "__main__":
    allc, counts = [], {}
    collect("data/manifest_perfprep.jsonl", allc, counts)
    collect("data/manifest_perfprep_batch.jsonl", allc, counts)
    open("data/perfprep_candidates.jsonl", "w").write("".join(json.dumps(c) + "\n" for c in allc))
    print("run counts:", counts, "| total candidates:", len(allc))
    print("=== TOP 15 (evidence+build+contam+feasible) ===")
    for c in sorted(allc, key=lambda x: -score(x))[:15]:
        print(f"━━ [{score(c)}] {c.get('library')} {c.get('feature_ref','')} | build:{str(c.get('buildability'))[:4]} contam:{str(c.get('contamination'))[:4]} feas:{str(c.get('session_feasible'))[:8]}")
        print(f"   FEATURE: {(c.get('feature') or '')[:100]}")
        print(f"   PREP(hidden): {(c.get('perf_prep') or '')[:100]}")
        print(f"   evidence: {(c.get('evidence_quote') or '')[:95]}")
        print(f"   workload: {(c.get('workload') or '')[:80]} | before: {str(c.get('before_sha'))[:20]}")
