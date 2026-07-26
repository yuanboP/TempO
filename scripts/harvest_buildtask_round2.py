"""Harvest round-2 built task packages -> tasks_round2/ (staging). Reports self-validated oracle
discrimination (naive vs careful). Modal oracle-check promotes passing ones to tasks/."""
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

os.makedirs("tasks_round2", exist_ok=True)
ok=0; nopkg=0; pending=0
for l in open("data/manifest_buildtask_round2.jsonl"):
    m=json.loads(l)
    if not m.get("run_id"): continue
    lbl=(m.get("repo","?")+" "+str(m.get("feature_pr",""))[:22])
    run=getrun(m["run_id"]); st=run.get("status")
    if st not in ("completed","failed"):
        print(f"  {lbl:44} {st}"); pending+=1; continue
    d=obj(run.get("finalOutput") or "") or {}
    if "files" not in d:
        for a in run.get("artifacts") or []:
            ar=subprocess.run(["nodus","runs","artifact","--run",m["run_id"],"--artifact",a["id"]],capture_output=True,text=True,timeout=60,env={**os.environ})
            try:
                dd=obj(urllib.request.urlopen(json.loads(ar.stdout).get("url")).read().decode())
                if dd and "files" in dd: d=dd; break
            except Exception: pass
    if "files" not in d:
        print(f"  {lbl:44} {st} — no package"); nopkg+=1; continue
    name=d.get("task_name") or ("perfprep-"+m["repo"].split("/")[-1])
    tdir=os.path.join("tasks_round2",name); os.makedirs(tdir,exist_ok=True)
    for fn,content in (d.get("files") or {}).items():
        p=os.path.join(tdir,fn)
        if os.path.dirname(p)!=tdir: os.makedirs(os.path.dirname(p),exist_ok=True)
        open(p,"w").write(content if isinstance(content,str) else json.dumps(content))
    ov=d.get("oracle_validated") or {}
    ok+=1
    print(f"  {lbl:44} ✓ {name} | build={str(d.get('buildable','?'))[:14]} | naive={ov.get('naive_metric','?')} careful={ov.get('careful_metric','?')} ratio={ov.get('ratio_or_delta','?')}")
print(f"\n包成功={ok} 无包={nopkg} 未完={pending}  → tasks_round2/")
