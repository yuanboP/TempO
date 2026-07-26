"""Harvest R4 why-easy runs -> data/r4_whyeasy.json + category summary.
Usage: python3 scripts/harvest_r4_whyeasy.py
"""
import json, subprocess, os, re, urllib.request
from collections import Counter

MANIFEST = "data/manifest_r4_whyeasy.jsonl"
OUT = "data/r4_whyeasy.json"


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
    return urllib.request.urlopen(json.loads(r.stdout).get("url")).read().decode("utf-8", "ignore")


def extract(text):
    if not text:
        return None
    m = re.search(r"\{.*\}", text, re.DOTALL)
    try:
        return json.loads(m.group(0)) if m else None
    except Exception:
        return None


def main():
    recs = {}
    for l in open(MANIFEST):
        m = json.loads(l)
        if m.get("run_id"):
            recs[m["task"]] = m["run_id"]
    results, pending = [], 0
    for task, rid in sorted(recs.items()):
        run = getrun(rid)
        if run.get("status") not in ("completed", "failed"):
            pending += 1
            continue
        j = extract(run.get("finalOutput") or run.get("output"))
        if j is None:
            for a in run.get("artifacts") or []:
                if "whyeasy" in (a.get("path") or a.get("name") or ""):
                    try:
                        j = extract(dl(rid, a["id"]))
                    except Exception:
                        pass
                    break
        if j is None:
            results.append({"task": task, "why_easy": "NO_RESULT"})
            continue
        j.setdefault("task", task)
        results.append(j)
    json.dump(results, open(OUT, "w"), indent=1)
    print(f"harvested {len(results)}/{len(recs)}  (pending={pending}) -> {OUT}")
    if results:
        print("\n=== why_easy categories ===")
        for k, n in Counter(x.get("why_easy", "?") for x in results).most_common():
            print(f"  {n:3}  {k}")
        print("\n=== recommend ===")
        for k, n in Counter(x.get("recommend", "?") for x in results).most_common():
            print(f"  {n:3}  {k}")
        print("\n=== per task ===")
        for x in sorted(results, key=lambda z: z.get("recommend", "")):
            print(f"  [{x.get('recommend','?'):11}] {x.get('why_easy','?'):22} {x['task'].replace('perfprep-','')}")
            ev = (x.get('evidence') or '')[:150]
            if ev: print(f"        {ev}")
    return pending


if __name__ == "__main__":
    main()
