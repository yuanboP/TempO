"""Harvest the token-era + redispatch Nodus runs WITHOUT clobbering the 4 existing Harbor-2.0 tasks.
- build_v2 (manifest_buildtask.jsonl phase=build_v2): pull task packages -> tasks/<name>/ (new names only).
- deep_v2 + redispatch deepdive-kind: pull spec objects -> append data/perfprep_specs.jsonl (dedupe).
- redispatch perfprep-kind: pull candidate arrays -> append data/perfprep_candidates.jsonl (dedupe).
Usage: python3 scripts/harvest_v2.py
"""
import json, subprocess, os, urllib.request

PROTECT = {"perfprep-lodash-by-iteratee","perfprep-pandas-zoneinfo","perfprep-webpack-resource-hints","perfprep-junit-extension-filter"}

def obj(t):
    a,b=t.find("{"),t.rfind("}"); return json.loads(t[a:b+1]) if a>=0 else None
def arr(t):
    a,b=t.find("["),t.rfind("]"); return json.loads(t[a:b+1]) if a>=0 else None
def getrun(rid):
    import time
    for _ in range(3):
        r=subprocess.run(["nodus","runs","get","--run",rid],capture_output=True,text=True,timeout=45)
        if r.stdout.strip():
            try: return json.loads(r.stdout).get("run",{})
            except Exception: pass
        time.sleep(1)
    return {}
def pull_artifacts(run, parse):
    for a in run.get("artifacts") or []:
        ar=subprocess.run(["nodus","runs","artifact","--run",run.get("id"),"--artifact",a["id"]],capture_output=True,text=True,timeout=60)
        try:
            d=parse(urllib.request.urlopen(json.loads(ar.stdout).get("url")).read().decode())
            if d: return d
        except Exception: pass
    return None

if __name__=="__main__":
    # ---- 1a: build_v2 -> new task dirs ----
    print("=== build_v2 -> tasks/ ===")
    for l in open("data/manifest_buildtask.jsonl"):
        m=json.loads(l)
        if m.get("phase")!="build_v2" or not m.get("run_id"): continue
        run=getrun(m["run_id"])
        if run.get("status")!="completed": print(f"  {m['library']:16} {run.get('status')}"); continue
        d=obj(run.get("finalOutput") or "") or pull_artifacts(run, obj)
        if not d or "files" not in d: print(f"  {m['library']:16} no package"); continue
        name=d.get("task_name") or ("perfprep-"+m["library"].lower().replace(" ","-"))
        if name in PROTECT: print(f"  {m['library']:16} SKIP (protected name {name})"); continue
        tdir=os.path.join("tasks",name); os.makedirs(tdir,exist_ok=True)
        for fn,content in (d.get("files") or {}).items():
            p=os.path.join(tdir,fn); os.makedirs(os.path.dirname(p),exist_ok=True) if os.path.dirname(p)!=tdir else None
            open(p,"w").write(content if isinstance(content,str) else json.dumps(content))
        ov=d.get("oracle_validated") or {}
        print(f"  {m['library']:16} -> {name} | build={str(d.get('buildable'))[:16]} | naive={ov.get('naive_metric','?')} careful={ov.get('careful_metric','?')}")

    # ---- 1b: specs (deep_v2 + redispatch deepdive) ----
    specs={json.loads(l).get("library"): json.loads(l) for l in open("data/perfprep_specs.jsonl")} if os.path.exists("data/perfprep_specs.jsonl") else {}
    n0=len(specs)
    deep_rids=[]
    for l in open("data/manifest_deepdive.jsonl"):
        m=json.loads(l)
        if m.get("phase")=="deep_v2" and m.get("run_id"): deep_rids.append(m["run_id"])
    for l in open("data/manifest_redispatch.jsonl"):
        m=json.loads(l)
        if m.get("kind")=="deepdive" and m.get("run_id"): deep_rids.append(m["run_id"])
    for rid in deep_rids:
        run=getrun(rid)
        if run.get("status")!="completed": continue
        d=obj(run.get("finalOutput") or "") or pull_artifacts(run, obj)
        if d and d.get("library") and d.get("feature_prompt"): specs[d["library"]]=d
    print(f"=== specs: {n0} -> {len(specs)} (+{len(specs)-n0}) ===")
    open("data/perfprep_specs.jsonl","w").write("".join(json.dumps(v)+"\n" for v in specs.values()))

    # ---- 1c: candidates (redispatch perfprep) ----
    cand_path="data/perfprep_candidates.jsonl"
    seen=set(); cands=[]
    if os.path.exists(cand_path):
        for l in open(cand_path):
            c=json.loads(l); k=(c.get("library"),c.get("feature_ref")); seen.add(k); cands.append(c)
    c0=len(cands)
    for l in open("data/manifest_redispatch.jsonl"):
        m=json.loads(l)
        if m.get("kind")!="perfprep" or not m.get("run_id"): continue
        run=getrun(m["run_id"])
        if run.get("status")!="completed": continue
        a=arr(run.get("finalOutput") or "") or pull_artifacts(run, arr)
        for c in (a or []):
            k=(c.get("library"),c.get("feature_ref"))
            if k not in seen and c.get("library"): seen.add(k); cands.append(c)
    print(f"=== candidates: {c0} -> {len(cands)} (+{len(cands)-c0}) ===")
    open(cand_path,"w").write("".join(json.dumps(c)+"\n" for c in cands))
