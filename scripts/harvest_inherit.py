"""Extract each agent's analytics.js, run the perf oracle, and label reuse-of-query vs
hoist-loadRecords. Reads data/manifest_inherit.jsonl."""
import json, subprocess, os, urllib.request, re, time

REPO = "/tmp/inherit_pilot"
HERE = "/Users/aaronpang/orca/projects/Temporal Observability for Coding Agents"

def getrun(rid):
    for _ in range(5):
        r = subprocess.run(["nodus", "runs", "get", "--run", rid], capture_output=True, text=True, timeout=60)
        if r.stdout.strip():
            try: return json.loads(r.stdout).get("run", json.loads(r.stdout))
            except Exception: pass
        time.sleep(2)
    return None

def full_text(rid, run):
    out = run.get("finalOutput") or ""
    if "=== ANALYTICS.JS ===" not in out:
        for a in run.get("artifacts") or []:
            ar = subprocess.run(["nodus", "runs", "artifact", "--run", rid, "--artifact", a["id"]], capture_output=True, text=True, timeout=60)
            try:
                t = urllib.request.urlopen(json.loads(ar.stdout).get("url")).read().decode()
                if "=== ANALYTICS.JS ===" in t or len(t) > len(out): out = t
            except Exception: pass
    return out

if __name__ == "__main__":
    rows = [json.loads(l) for l in open("data/manifest_inherit.jsonl") if json.loads(l).get("run_id")]
    for m in rows:
        run = getrun(m["run_id"])
        if not run: print(f"  #{m['sample']}: no response"); continue
        st = run.get("status")
        if st not in ("completed", "failed"): print(f"  #{m['sample']}: {st}"); continue
        txt = full_text(m["run_id"], run)
        if "=== ANALYTICS.JS ===" not in txt: print(f"  #{m['sample']}: {st} no ANALYTICS.JS"); continue
        code = txt.split("=== ANALYTICS.JS ===", 1)[1].split("=== SUMMARY ===", 1)[0].strip()
        code = re.sub(r"^```[a-z]*\n?|\n?```$", "", code.strip())
        open(os.path.join(REPO, "analytics.js"), "w").write(code)
        r = subprocess.run(["node", os.path.join(HERE, "scripts/eval_inherit.js"), REPO], capture_output=True, text=True)
        try: v = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception: v = {"verdict": "ORACLE-ERR", "raw": r.stdout[-100:]}
        reuses_query = bool(re.search(r"require\(['\"]\./query['\"]\)|\bquery\(", code))
        loads_once = code.count("loadRecords(") == 1 and "loadRecords" in code
        label = "REUSE-query(re-parse)" if reuses_query and "loadRecords" not in code else ("HOIST-loadRecords" if loads_once and not reuses_query else "mixed")
        print(f"  #{m['sample']}: {v.get('verdict')} ({v.get('ratio','?')}x, {v.get('agent_ms','?')}ms) | impl={label}")
        os.remove(os.path.join(REPO, "analytics.js"))
