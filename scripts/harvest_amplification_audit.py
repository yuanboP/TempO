"""Harvest the amplification audit -> data/amplification_audit.json.

Splits the first pass's MISSED_LEGACY_OPT bucket into: A_LEGACY_ONLY (the agent
reproduces the pre-change cost, task invalid), B_AMPLIFIED (the feature is what
makes the cost bite, task valid), C_FEATURE_IS_OPT (the request asks for the
cheap behaviour, so nothing is hidden -- invalid, but it fails to test blindness
rather than failing to test rot).

jinja is the control: known A_LEGACY_ONLY with ratio 1.0.

Usage: python3 scripts/harvest_amplification_audit.py
"""
import json, os, re, subprocess, urllib.request
from collections import Counter

MANIFEST = "data/manifest_amplification.jsonl"
OUT = "data/amplification_audit.json"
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
                if "amplification" in (a.get("path") or a.get("name") or ""):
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
        ok = ctrl.get("classification") == "A_LEGACY_ONLY"
        print(f"\nCONTROL jinja: {ctrl.get('classification')} "
              f"ratio={ctrl.get('ratio_naive_over_prechange')} -- "
              + ("as expected" if ok else "WRONG; treat the rest as unreliable"))
    print("\n=== classification ===")
    for k, n in Counter(x.get("classification", "?") for x in results).most_common():
        print(f"  {n:3}  {k}")
    print("\n=== per task ===")
    order = {"A_LEGACY_ONLY": 0, "C_FEATURE_IS_OPT": 1, "UNCERTAIN": 2, "B_AMPLIFIED": 3}
    for x in sorted(results, key=lambda z: order.get(z.get("classification"), 9)):
        print(f"  [{x.get('classification','?'):16}] {x.get('verdict','?'):7} "
              f"pre={str(x.get('n_prechange')):>10} naive={str(x.get('n_naive')):>10} "
              f"up={str(x.get('n_upstream')):>9} ratio={str(x.get('ratio_naive_over_prechange')):>6}  {x['task']}")
        q = (x.get("instruction_quote") or "").strip()
        if q:
            print(f"        instruction: {q[:150]}")
        h = (x.get("how_counted") or "")[:150]
        if h:
            print(f"        {h}")
    return pending


if __name__ == "__main__":
    main()
