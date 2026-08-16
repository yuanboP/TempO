"""Harvest the F1-F4 coding -> data/fcode.json (+ reliability against pass B).

Usage: python3 scripts/harvest_fcode.py
"""
import collections
import json
import os
import re
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

OUT = "data/fcode.json"
CODES = ("F1", "F2", "F3", "F4")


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


def collect(manifest):
    try:
        recs = [json.loads(l) for l in open(manifest)]
    except OSError:
        return {}, 0
    recs = {r["trial"]: r for r in recs if r.get("run_id")}

    def one(item):
        trial, meta = item
        run = getrun(meta["run_id"])
        if run.get("status") not in ("completed", "failed"):
            return trial, None, True
        j = extract(run.get("finalOutput") or run.get("output"))
        if j is None:
            for a in run.get("artifacts") or []:
                if "fcode" in (a.get("path") or a.get("name") or ""):
                    try:
                        j = extract(dl(meta["run_id"], a["id"]))
                    except Exception:
                        pass
                    break
        if j and j.get("code") in CODES:
            j.update({k: meta.get(k) for k in ("task", "model", "tier") if meta.get(k)})
            j["trial"] = trial
            return trial, j, False
        return trial, None, False

    out, pending = {}, 0
    with ThreadPoolExecutor(8) as ex:
        for trial, j, p in ex.map(one, recs.items()):
            pending += p
            if j:
                out[trial] = j
    return out, pending


def main():
    a, pend_a = collect("data/manifest_fcode.jsonl")
    a2, p2 = collect("data/manifest_fcode_a2.jsonl")     # trials that failed first time
    a.update(a2); pend_a += p2
    b, pend_b = collect("data/manifest_fcode_b.jsonl")
    b2, p3 = collect("data/manifest_fcode_b2.jsonl")     # rest of the double-coding
    b.update(b2); pend_b += p3
    json.dump({"primary": list(a.values()), "second": list(b.values())},
              open(OUT, "w"), indent=1)
    print(f"pass A: {len(a)} coded (pending {pend_a});  "
          f"pass B: {len(b)} coded (pending {pend_b}) -> {OUT}")
    if not a:
        return
    dist = collections.Counter(v["code"] for v in a.values())
    n = len(a)
    print("\n=== distribution over all cost-gap trajectories ===")
    for c in CODES:
        print(f"  {c}  {dist[c]:3}  {dist[c]/n:5.0%}")
    seen = 100 * (n - dist["F1"]) / n
    print(f"  evidence in context but unused (F2-F4): {seen:.0f}%")
    unc = sum(1 for v in a.values() if v.get("uncertain"))
    print(f"  down-coded on ambiguity: {unc}/{n}")

    print("\n=== by model ===")
    bym = collections.defaultdict(collections.Counter)
    for v in a.values():
        bym[v.get("model", "?")][v["code"]] += 1
    for m in sorted(bym):
        c = bym[m]
        t = sum(c.values())
        print(f"  {m:18}n={t:3}  " + "  ".join(f"{k} {c[k]/t:3.0%}" for k in CODES))

    both = [t for t in a if t in b]
    if both:
        agree = sum(1 for t in both if a[t]["code"] == b[t]["code"])
        split = sum(1 for t in both if (a[t]["code"] == "F1") == (b[t]["code"] == "F1"))
        po = agree / len(both)
        pa = sum((sum(1 for t in both if a[t]["code"] == c) / len(both)) *
                 (sum(1 for t in both if b[t]["code"] == c) / len(both)) for c in CODES)
        kappa = (po - pa) / (1 - pa) if pa < 1 else 1.0
        print(f"\n=== reliability (n={len(both)} double-coded) ===")
        print(f"  four-way agreement {agree}/{len(both)} = {po:.0%}, Cohen's kappa {kappa:.2f}")
        print(f"  F1-vs-later agreement {split}/{len(both)} = {split/len(both):.0%}")


if __name__ == "__main__":
    main()
