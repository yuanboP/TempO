"""Harvest round-2 deep-dive: extract JSON object per run, score, write data/deepdive_round2.jsonl."""
import json, subprocess, os

def getrun(rid):
    r=subprocess.run(["nodus","runs","get","--run",rid],capture_output=True,text=True,timeout=40,env={**os.environ})
    try: return json.loads(r.stdout).get("run", json.loads(r.stdout))
    except Exception: return {}

def obj(text):
    a=text.find("{"); b=text.rfind("}")
    if a<0 or b<=a: return None
    try: return json.loads(text[a:b+1])
    except Exception: return None

def score(c):
    b=str(c.get("buildability","")); ct=str(c.get("contamination","")); f=str(c.get("session_feasible",""))
    s=0
    s+= 2 if b.startswith("high") else 1 if b.startswith("med") else 0
    s+= 2 if ct.startswith("low") else 1 if ct.startswith("med") else 0
    s+= 2 if f.startswith("yes") else 1 if f.startswith("partial") else 0
    s+= 1 if len(str(c.get("perf_workload") or ""))>15 else 0
    s+= 1 if len(str(c.get("eval_oracle") or ""))>15 else 0      # 具体 oracle
    s+= 1 if len(str(c.get("hidden_prep") or ""))>15 else 0      # 隐藏 prep 说清
    s+= 1 if len(str(c.get("before_sha") or ""))>6 else 0
    return s

man=[json.loads(l) for l in open("data/manifest_deepdive_round2.jsonl") if json.loads(l).get("run_id")]
counts={}; out=[]
for m in man:
    run=getrun(m["run_id"]); st=run.get("status","?")
    counts[st]=counts.get(st,0)+1
    if st not in ("completed","failed"): continue
    o=obj(run.get("finalOutput") or "")
    if o: o["_score"]=score(o); out.append(o)
print("status:",counts)
out.sort(key=lambda x:-x["_score"])
strong=[o for o in out if o["_score"]>=9]
print(f"deep-dived {len(out)}  |  强候选(score>=9,可进 build): {len(strong)}")
with open("data/deepdive_round2.jsonl","w") as f:
    for o in out: f.write(json.dumps(o)+"\n")
for o in strong[:20]:
    print(f"  [{o['_score']}] {o.get('repo','?')} {o.get('feature_pr',o.get('feature_ref',''))} | build={o.get('buildability','?')[:4]} contam={o.get('contamination','?')[:4]}")
