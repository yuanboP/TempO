"""Harvest rot-check runs -> data/deepseek_audit.json + verdict summary."""
import json, subprocess, os, re, urllib.request

MANIFEST = "data/manifest_deepseek_audit.jsonl"
OUT = "data/deepseek_audit.json"


def getrun(rid):
    r = subprocess.run(["nodus", "runs", "get", "--run", rid], capture_output=True, text=True, timeout=40, env={**os.environ})
    try:
        return json.loads(r.stdout).get("run", {})
    except Exception:
        return {}


def dl(rid, aid):
    r = subprocess.run(["nodus", "runs", "artifact", "--run", rid, "--artifact", aid], capture_output=True, text=True, timeout=60, env={**os.environ})
    return urllib.request.urlopen(json.loads(r.stdout).get("url")).read().decode("utf-8", "ignore")


def extract(t):
    if not t:
        return None
    m = re.search(r"\{.*\}", t, re.DOTALL)
    try:
        return json.loads(m.group(0)) if m else None
    except Exception:
        return None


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
            if "deepseekaudit" in (a.get("path") or a.get("name") or ""):
                try:
                    j = extract(dl(rid, a["id"]))
                except Exception:
                    pass
                break
    j = j or {"task": task, "verdict": "NO_RESULT"}
    j.setdefault("task", task)
    results.append(j)
json.dump(results, open(OUT, "w"), indent=1)
print(f"harvested {len(results)}/{len(recs)} (pending={pending}) -> {OUT}")
for r in results:
    print(f"  [{r.get('cause','?'):16}] {r.get('verdict','')[:4]:4} engaged={r.get('engaged')}  {r['task'].replace('perfprep-','')}")
    print(f"      -> {r.get('recommend','')}: {(r.get('evidence') or '')[:130]}")
    print(f"      {(r.get('evidence') or '')[:180]}")
