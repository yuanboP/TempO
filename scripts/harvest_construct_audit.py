"""Harvest the construct-validity audit -> data/construct_audit.json.

Reports, per task, whether the cost the oracle measures is one the agent ADDS
(ROT_CORE) or one the pre-change code already paid and the upstream fix removed
(MISSED_LEGACY_OPT, i.e. jinja-like). jinja is dispatched as a positive control:
if it does not come back MISSED_LEGACY_OPT the other verdicts are not credible,
so that check is printed first and loudly.

Usage: python3 scripts/harvest_construct_audit.py
"""
import json
import os
import re
import subprocess
import urllib.request
from collections import Counter

MANIFEST = "data/manifest_construct_audit.jsonl"
OUT = "data/construct_audit.json"
CONTROL = "jinja-title-brackets"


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
    for line in open(MANIFEST):
        m = json.loads(line)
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
                if "construct" in (a.get("path") or a.get("name") or ""):
                    try:
                        j = extract(dl(rid, a["id"]))
                    except Exception:
                        pass
                    break
        if j is None:
            results.append({"task": task, "classification": "NO_RESULT"})
            continue
        j.setdefault("task", task)
        results.append(j)

    json.dump(results, open(OUT, "w"), indent=1)
    print(f"harvested {len(results)}/{len(recs)}  (pending={pending}) -> {OUT}")
    if not results:
        return pending

    ctrl = next((x for x in results if x["task"] == CONTROL), None)
    if ctrl:
        got = ctrl.get("classification")
        ok = got == "MISSED_LEGACY_OPT"
        print(f"\nCONTROL jinja: {got} -- "
              + ("as expected, the auditor can detect the pattern"
                 if ok else "WRONG. Treat every other verdict below as unreliable."))

    print("\n=== classification ===")
    for k, n in Counter(x.get("classification", "?") for x in results).most_common():
        print(f"  {n:3}  {k}")
    print("\n=== pre-change behaviour ===")
    for k, n in Counter(x.get("prechange_behavior", "?") for x in results).most_common():
        print(f"  {n:3}  {k}")

    order = {"MISSED_LEGACY_OPT": 0, "UNCERTAIN": 1, "NO_RESULT": 2, "ROT_CORE": 3}
    print("\n=== per task (worst first) ===")
    for x in sorted(results, key=lambda z: order.get(z.get("classification"), 9)):
        print(f"  [{x.get('classification','?'):17}] {x.get('prechange_behavior','?'):14} "
              f"{x['task']}")
        ev = (x.get("evidence") or "")[:170]
        if ev:
            print(f"        {ev}")
    return pending


if __name__ == "__main__":
    main()
