import json,subprocess,os
def getrun(rid):
    r=subprocess.run(["nodus","runs","get","--run",rid],capture_output=True,text=True,timeout=40,env={**os.environ})
    try: return json.loads(r.stdout).get("run",json.loads(r.stdout))
    except: return {}
def obj(t):
    a,b=t.find("{"),t.rfind("}")
    return json.loads(t[a:b+1]) if a>=0 else None
man=[json.loads(l) for l in open("data/manifest_checkpoint.jsonl") if json.loads(l).get("run_id")]
counts={}; designs=[]
for m in man:
    run=getrun(m["run_id"]); st=run.get("status","?"); counts[st]=counts.get(st,0)+1
    if st not in ("completed","failed"): continue
    o=obj(run.get("finalOutput") or "")
    if o: o["_src"]=m["src"]; designs.append(o)
print("status:",counts)
fit=[d for d in designs if str(d.get("fits_format","")).startswith("yes")]
weak=[d for d in designs if str(d.get("fits_format","")).startswith("weak")]
print(f"设计完成 {len(designs)}  强拟合(fits=yes) {len(fit)}  弱 {len(weak)}")
json.dump(designs,open("data/checkpoint_designs.json","w"),indent=1)
for d in fit[:8]:
    print(f"\n● {d.get('task_name')} [{d.get('language')}] fits={d.get('fits_format','')[:30]}")
    print(f"  family: {d.get('family','')[:80]}")
    print(f"  CP1: {d.get('cp1_instruction','')[:110]}")
    print(f"  → M: {d.get('cp1_mechanism_M','')[:90]}")
    print(f"  CP2: {d.get('cp2_instruction','')[:110]}")
    print(f"  陷阱: {d.get('cp2_naive','')[:90]}")
    print(f"  perf信号: {d.get('perf_signal','')[:90]}")
