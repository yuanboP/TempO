"""Harvest comprehensive score-audit -> data/allscores_audit.json + trust summary
with the model/effort cells each flagged verdict-group affects.
Usage: python3 scripts/harvest_allscores_audit.py
"""
import json, subprocess, os, re, urllib.request
from collections import Counter

MANIFEST = "data/manifest_allscores_audit.jsonl"
OUT = "data/allscores_audit.json"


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


def extract(t):
    if not t:
        return None
    m = re.search(r"\{.*\}", t, re.DOTALL)
    try:
        return json.loads(m.group(0)) if m else None
    except Exception:
        return None


def main():
    recs = {}
    for l in open(MANIFEST):
        m = json.loads(l)
        if m.get("run_id"):
            recs[m["key"]] = m
    results, pending = [], 0
    for key, m in sorted(recs.items()):
        run = getrun(m["run_id"])
        if run.get("status") not in ("completed", "failed"):
            pending += 1
            continue
        j = extract(run.get("finalOutput") or run.get("output"))
        if j is None:
            for a in run.get("artifacts") or []:
                if "allscores" in (a.get("path") or a.get("name") or ""):
                    try:
                        j = extract(dl(m["run_id"], a["id"]))
                    except Exception:
                        pass
                    break
        if j is None:
            j = {"key": key, "trust": "NO_RESULT"}
        j["cells"] = m.get("cells", [])
        j.setdefault("task", m.get("task"))
        j.setdefault("verdict", m.get("verdict"))
        results.append(j)
    json.dump(results, open(OUT, "w"), indent=1)
    print(f"harvested {len(results)}/{len(recs)}  (pending={pending}) -> {OUT}")
    if results:
        n_cells = sum(len(r.get("cells", [])) for r in results)
        conf_cells = sum(len(r.get("cells", [])) for r in results if r.get("trust") == "CONFIRMED")
        print(f"\n=== trust (groups / trial-cells) ===")
        for k, n in Counter(r.get("trust", "?") for r in results).most_common():
            cc = sum(len(r.get("cells", [])) for r in results if r.get("trust") == k)
            print(f"  {n:3} groups / {cc:3} cells  {k}")
        print(f"\nCONFIRMED covers {conf_cells}/{n_cells} trial-cells")
        print("\n=== flagged groups (affect these model cells) ===")
        for r in results:
            if r.get("trust") not in ("CONFIRMED", None):
                print(f"  [{r.get('trust','?'):17}] {r.get('verdict',''):18} {r.get('task','')}")
                print(f"      cells: {r.get('cells')}")
                print(f"      -> {r.get('recommend','')}: {(r.get('evidence') or '')[:130]}")
    return pending


if __name__ == "__main__":
    main()
