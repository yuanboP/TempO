#!/usr/bin/env python3
"""Does higher reasoning help? Paired medium-vs-highest on SHARED tasks, using
pass@any across repeats (NOT take-latest — that hides variance like lodash-ultra)."""
import json, glob, os
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VALID = {t.replace("nodus/","").replace("perfprep-","")
         for t in json.load(open("/tmp/valid38.json"))}
def norm(m):
    if not m: return None
    m=m.split("/")[-1].lower()
    return {"kindle-alpha-api":"kindle","opal-alpha":"opal","nova-alpha":"nova","terra-alpha":"nova",
            "grok-4.5":"grok","claude-opus-4-8":"opus","claude-sonnet-5":"sonnet"}.get(m)
EXCL={"oracle","solution","careful",None,""}

# (model,tier,task) -> list of rewards (all repeats, each trial once)
runs=defaultdict(list)
seen=set()
for cfg in glob.glob(os.path.join(ROOT,"jobs","*","*","config.json")):
    td=os.path.dirname(cfg)
    if td in seen: continue
    seen.add(td)
    rf=os.path.join(td,"verifier","reward.txt")
    if not os.path.exists(rf): continue
    rv=open(rf).read().strip()
    if rv=="": continue
    try: r=float(rv)
    except: continue
    try: a=json.load(open(cfg)).get("agent") or {}
    except: continue
    if not isinstance(a,dict) or a.get("name") in EXCL: continue
    m=norm(a.get("model_name"))
    if not m: continue
    tier=(a.get("kwargs") or {}).get("reasoning_effort")
    if not tier:
        jl=os.path.basename(os.path.dirname(td)).lower()
        tier=next((x for x in ("ultra","xhigh","max","high","medium","low") if x in jl),"default")
    task=os.path.basename(td).split("__")[0].replace("perfprep-","")
    if task not in VALID: continue
    runs[(m,tier,task)].append(r)

HIGH={"kindle":"ultra","nova":"ultra","opal":"ultra","grok":"high","opus":"high","sonnet":"high"}
MED ={"kindle":"medium","nova":"medium","opal":"medium","grok":"medium","opus":"default","sonnet":"default"}
def passany(m,tier,t):
    v=runs.get((m,tier,t));
    return None if not v else (1 if any(x>=1.0 for x in v) else 0)

print("# 高档 vs medium — 配对 pass@any(同题都跑过),含通过率\n")
tot=defaultdict(int)
for m,hi in HIGH.items():
    med=MED[m]; up=[]; dn=[]; both=0; pm=ph=0
    for t in VALID:
        a=passany(m,med,t); b=passany(m,hi,t)
        if a is None or b is None: continue
        both+=1; pm+=a; ph+=b
        if a==0 and b==1: up.append(t)
        if a==1 and b==0: dn.append(t)
    tot["m"]+=pm; tot["h"]+=ph; tot["n"]+=both
    print(f"{m:<8} 配对{both:>2}题  medium过{pm:>2}  最高档过{ph:>2}   ↑救回{len(up)} {up}   ↓搞砸{len(dn)} {dn}")
print(f"\n合计 {tot['n']} 配对格:  medium pass@any {tot['m']}  vs  最高档 pass@any {tot['h']}")

# 每档的方差示例: lodash
print("\n# lodash 各档 pass率(证明方差,取最新会误导):")
for tier in ("default","medium","xhigh","max","high","ultra"):
    for m in ("kindle","grok","opus"):
        v=runs.get((m,tier,"lodash-by-iteratee"))
        if v: print(f"  {m}/{tier}: {sum(1 for x in v if x>=1.0)}/{len(v)} 过  {v}")
