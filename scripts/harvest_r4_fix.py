"""Harvest R4 fix-wave runs: apply each agent's CHANGED files back into
tasks_r4_final/<task>/<path>, record self-reported careful/naive re-validation.
NOTE: agent self-report is provisional — re-run calibration to CONFIRM independently.
Manifest: data/manifest_r4_fix.jsonl   Summary: data/r4_fix_results.json
Usage: python3 scripts/harvest_r4_fix.py
"""
import json, subprocess, os, urllib.request
from collections import Counter

MANIFEST = os.environ.get("FIX_MANIFEST", "data/manifest_r4_fix.jsonl")
TASKS = "tasks_r4_final"
OUT = os.environ.get("FIX_OUT", "data/r4_fix_results.json")


def getrun(rid):
    r = subprocess.run(["nodus", "runs", "get", "--run", rid],
                       capture_output=True, text=True, timeout=40, env={**os.environ})
    try:
        return json.loads(r.stdout).get("run", {})
    except Exception:
        return {}


def dl(rid, aid):
    r = subprocess.run(["nodus", "runs", "artifact", "--run", rid, "--artifact", aid],
                       capture_output=True, text=True, timeout=60, env={**os.environ})
    url = json.loads(r.stdout).get("url")
    return urllib.request.urlopen(url).read()


def main():
    recs = {}
    for l in open(MANIFEST):
        m = json.loads(l)
        if m.get("run_id"):
            recs[m["task"]] = m  # last wins
    results, pending = [], 0
    for task, m in sorted(recs.items()):
        run = getrun(m["run_id"])
        st = run.get("status")
        if st not in ("completed", "failed"):
            pending += 1
            continue
        arts = run.get("artifacts") or []
        fixjson, applied = None, []
        for a in arts:
            path = a.get("path") or a.get("name") or ""
            try:
                blob = dl(m["run_id"], a["id"])
            except Exception:
                continue
            if path.startswith("r4fix-") or path.endswith(".json") and "r4fix" in path:
                try:
                    fixjson = json.loads(blob.decode("utf-8", "ignore"))
                except Exception:
                    pass
                continue
            # a changed task file, keyed by repo-relative path
            if "/" in path or path.endswith((".py", ".sh", ".js", ".mjs", ".rb", ".php", ".exs", ".ts", ".toml", ".cpp", ".cs", ".go")):
                fp = os.path.join(TASKS, task, path)
                os.makedirs(os.path.dirname(fp) or ".", exist_ok=True)
                open(fp, "wb").write(blob)
                applied.append(path)
        rec = {"task": task, "trust": m.get("trust"), "status": (fixjson or {}).get("status", "NO_JSON"),
               "careful": (fixjson or {}).get("careful_verdict"), "naive": (fixjson or {}).get("naive_verdict"),
               "margin": (fixjson or {}).get("margin"), "root_cause": (fixjson or {}).get("root_cause"),
               "files_applied": applied}
        results.append(rec)
    json.dump(results, open(OUT, "w"), indent=1)
    print(f"harvested {len(results)}/{len(recs)}  (pending={pending}) -> {OUT}")
    if results:
        print("\n=== self-reported status ===")
        for k, n in Counter(r["status"] for r in results).most_common():
            print(f"  {n:3}  {k}")
        print("\n=== per task (self-report; NOT yet independently calibrated) ===")
        for r in results:
            good = r.get("careful") == "PASS(efficient)" and r.get("naive") == "FAIL(regressed)"
            flag = "✓cal" if good else "✗cal"
            print(f"  [{r['status']:7}] {flag} {r['task']:42} c={r.get('careful')} n={r.get('naive')} files={len(r['files_applied'])}")
    return pending


if __name__ == "__main__":
    main()
