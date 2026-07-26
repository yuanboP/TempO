"""Harvest reorged round-2 tasks -> tasks/<name>/ (Harbor 2.0 structure). Reports self-verified status.
Modal oracle-check is the final gate before counting them."""
import json, subprocess, os, urllib.request, time

def obj(t):
    a,b=t.find("{"),t.rfind("}")
    return json.loads(t[a:b+1]) if a>=0 else None
def getrun(rid):
    for _ in range(3):
        r=subprocess.run(["nodus","runs","get","--run",rid],capture_output=True,text=True,timeout=40,env={**os.environ})
        if r.stdout.strip():
            try: return json.loads(r.stdout).get("run",{})
            except Exception: pass
        time.sleep(1)
    return {}

ok=nopkg=pending=0
for l in open("data/manifest_reorg_round2.jsonl"):
    m=json.loads(l)
    if not m.get("run_id"): continue
    run=getrun(m["run_id"]); st=run.get("status")
    if st not in ("completed","failed"): print(f"  {m['name']:42} {st}"); pending+=1; continue
    d=obj(run.get("finalOutput") or "") or {}
    if "files" not in d:
        for a in run.get("artifacts") or []:
            ar=subprocess.run(["nodus","runs","artifact","--run",m["run_id"],"--artifact",a["id"]],capture_output=True,text=True,timeout=60,env={**os.environ})
            try:
                dd=obj(urllib.request.urlopen(json.loads(ar.stdout).get("url")).read().decode())
                if dd and "files" in dd: d=dd; break
            except Exception: pass
    if "files" not in d: print(f"  {m['name']:42} {st} — no package"); nopkg+=1; continue
    name=d.get("task_name") or m["name"]; tdir="tasks/"+name; os.makedirs(tdir,exist_ok=True)
    for fn,content in (d.get("files") or {}).items():
        p=os.path.join(tdir,fn)
        if os.path.dirname(p)!=tdir: os.makedirs(os.path.dirname(p),exist_ok=True)
        open(p,"w").write(content if isinstance(content,str) else json.dumps(content))
    # normalize test.sh executable
    ver=str(d.get("verified",""))[:40]
    ok+=1
    print(f"  {name:42} ✓ verified={ver}")
print(f"\n写入 tasks/ = {ok}  无包={nopkg} 未完={pending}")
