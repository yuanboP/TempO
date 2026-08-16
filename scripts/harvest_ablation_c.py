"""Harvest the audit of the intervention's new correctness failures."""
import collections, json, os, re, subprocess, urllib.request
from concurrent.futures import ThreadPoolExecutor

MANIFEST, OUT = "data/manifest_ablation_c.jsonl", "data/ablation_c_audit.json"

def getrun(rid):
    r = subprocess.run(["nodus","runs","get","--run",rid],capture_output=True,text=True,timeout=40,env={**os.environ})
    try: return json.loads(r.stdout).get("run", {})
    except Exception: return {}

def dl(rid, aid):
    r = subprocess.run(["nodus","runs","artifact","--run",rid,"--artifact",aid],capture_output=True,text=True,timeout=60,env={**os.environ})
    return urllib.request.urlopen(json.loads(r.stdout).get("url")).read().decode("utf-8","ignore")

def extract(t):
    if not t: return None
    m = re.search(r"\{.*\}", t, re.DOTALL)
    try: return json.loads(m.group(0)) if m else None
    except Exception: return None

def one(rec):
    run = getrun(rec["run_id"])
    if run.get("status") not in ("completed","failed"): return rec["cell"], None, True
    j = extract(run.get("finalOutput") or run.get("output"))
    if j is None:
        for a in run.get("artifacts") or []:
            if "ablation-c" in (a.get("path") or a.get("name") or ""):
                try: j = extract(dl(rec["run_id"], a["id"]))
                except Exception: pass
                break
    if j: j.setdefault("cell", rec["cell"])
    return rec["cell"], j, False

def main():
    recs = [json.loads(l) for l in open(MANIFEST)]
    recs = [r for r in recs if r.get("run_id")]
    out, pending = {}, 0
    with ThreadPoolExecutor(8) as ex:
        for cell, j, p in ex.map(one, recs):
            pending += p
            if j: out[cell] = j
    json.dump(list(out.values()), open(OUT, "w"), indent=1)
    print(f"harvested {len(out)}/{len(recs)} (pending {pending}) -> {OUT}")
    if not out: return
    c = collections.Counter(v.get("verdict") for v in out.values())
    for k, n in c.most_common(): print(f"  {n:3}  {k}")
    print()
    for v in sorted(out.values(), key=lambda x: x.get("verdict","")):
        print(f"  [{v.get('verdict','?'):16}] touched={str(v.get('touched_by_patch')):5} {v['cell'][:48]}")
        q = (v.get("failing_assertion") or "")[:100]
        if q: print(f"      {q}")

if __name__ == "__main__":
    main()
