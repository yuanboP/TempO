"""Harvest R4 verdict-audit runs -> data/r4_verdictaudit.json + a trust summary.
Reads data/manifest_r4_verdictaudit.jsonl (task, verdict, run_id), pulls each run's
JSON (finalOutput first, artifact r4verdictaudit-*.json as fallback).
Usage: python3 scripts/harvest_r4_verdictaudit.py
"""
import json, subprocess, os, re, urllib.request, time
from collections import Counter

MANIFEST = "data/manifest_r4_verdictaudit.jsonl"
OUT = "data/r4_verdictaudit.json"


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
    return urllib.request.urlopen(url).read().decode("utf-8", "ignore")


def extract_json(text):
    if not text:
        return None
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def main():
    recs = [json.loads(l) for l in open(MANIFEST) if l.strip()]
    # dedup by task, keep last run_id
    by_task = {}
    for r in recs:
        if r.get("run_id"):
            by_task[r["task"]] = r
    results, pending = [], 0
    for task, r in sorted(by_task.items()):
        rid = r["run_id"]
        run = getrun(rid)
        st = run.get("status")
        if st not in ("completed", "failed"):
            pending += 1
            continue
        j = extract_json(run.get("finalOutput") or run.get("output"))
        if j is None:
            for a in run.get("artifacts") or []:
                if "verdictaudit" in (a.get("path") or a.get("name") or ""):
                    try:
                        j = extract_json(dl(rid, a["id"]))
                    except Exception:
                        pass
                    break
        if j is None:
            results.append({"task": task, "verdict": r["verdict"], "trust": "NO_RESULT"})
            continue
        j.setdefault("task", task)
        j.setdefault("verdict", r["verdict"])
        results.append(j)
    json.dump(results, open(OUT, "w"), indent=1)
    done = len(results)
    print(f"harvested {done}/{len(by_task)}  (pending={pending}) -> {OUT}")
    if done:
        print("\n=== trust ===")
        for k, n in Counter(x.get("trust", "?") for x in results).most_common():
            print(f"  {n:3}  {k}")
        print("\n=== flagged (not CONFIRMED) ===")
        for x in results:
            t = x.get("trust", "?")
            if t not in ("CONFIRMED",):
                print(f"  [{t:17}] {x.get('verdict',''):18} {x['task']}")
                print(f"      -> {x.get('recommend','')}: {(x.get('evidence') or '')[:140]}")
    return pending


if __name__ == "__main__":
    main()
