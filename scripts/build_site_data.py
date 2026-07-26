#!/usr/bin/env python3
"""Extract per-task data for the TempO site: feature, poison(trap), careful vs naive, perf gap,
per-model pass. Output site_data.json."""
import json, glob, os, re
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def rd(p):
    try: return open(p, encoding="utf-8", errors="ignore").read()
    except Exception: return ""

# deepdive rich data, index by library
dd = [json.loads(l) for l in open(os.path.join(ROOT,"data/deepdive_round2.jsonl"))] if os.path.exists(os.path.join(ROOT,"data/deepdive_round2.jsonl")) else []
dd_by_lib = defaultdict(list)
for e in dd: dd_by_lib[(e.get("library") or "").lower()].append(e)

def kwset(s): return set(re.findall(r"[a-z]{3,}", (s or "").lower()))

# per-task pass results (native scaffolds, exclude non-attempts)
def norm(m):
    m=(m or "").split("/")[-1].lower()
    return {"kindle-alpha-api":"Sol","gpt-5.6-sol":"Sol","nova-alpha":"Terra","gpt-5.6-terra":"Terra",
            "opal-alpha":"Luna","gpt-5.6-luna":"Luna","grok-4.5":"Grok"}.get(m)
passmap = defaultdict(lambda: defaultdict(lambda:-1))  # task -> {model: bestreward}
for cfg in glob.glob(os.path.join(ROOT,"jobs","*","*","config.json")):
    td=os.path.dirname(cfg); a=json.load(open(cfg)).get("agent") or {}
    if a.get("name") not in ("codex","grok-build"): continue
    m=norm(a.get("model_name"))
    if not m: continue
    rf=td+"/verifier/reward.txt"
    if not os.path.exists(rf) or not open(rf).read().strip(): continue
    if a.get("name")=="codex":
        ct=td+"/agent/codex.txt"
        if not os.path.exists(ct): continue
        sz=os.path.getsize(ct)
        with open(ct,"rb") as fh: fh.seek(max(0,sz-300)); tl=fh.read().decode("utf-8","ignore").lower()
        if sz<15000 or "invalid_api_key" in tl or "rate" in tl or "429" in tl: continue
    t=os.path.basename(td).split("__")[0].replace("perfprep-","")
    v=float(open(rf).read().strip())
    passmap[t][m]=max(passmap[t][m],v)

tasks=[]
for d in sorted(glob.glob(os.path.join(ROOT,"tasks","perfprep-*/"))):
    name=os.path.basename(d.rstrip("/")).replace("perfprep-","")
    toml=rd(d+"task.toml")
    desc=(re.search(r'description = "([^"]*)"',toml) or [None,""])[1]
    kw=re.search(r'keywords = \[([^\]]*)\]',toml)
    lang=(kw.group(1).split(",")[0].strip().strip('"') if kw else "").lower() or "?"
    instr=rd(d+"instruction.md").strip()
    # match a deepdive entry by the task's DISTINCTIVE tokens (id minus library) vs the feature.
    # avoids mis-assigning a round-2 sibling of the same library to a round-1 task.
    lib0=name.split("-")[0]
    spec=kwset(name.replace(lib0,"")+" "+desc) - {lib0}   # task-specific words
    best=None; bestscore=-1
    for lib,entries in dd_by_lib.items():
        if not lib or (lib not in name and lib0 not in lib): continue
        for e in entries:
            fk=kwset(e.get("feature_prompt","")+" "+e.get("hidden_prep",""))
            sc=len(spec & fk)
            if sc>bestscore: bestscore=sc; best=e
    e=best if bestscore>=3 else {}   # require 3+ task-specific tokens to match
    # per-model pass
    pm={}
    for m in ["Sol","Terra","Luna","Grok"]:
        v=passmap.get(name,{}).get(m,-1)
        pm[m]= "pass" if v>=1.0 else ("fail" if v>=0 else "n/a")
    solved=sum(1 for m in pm.values() if m=="pass")
    tested=sum(1 for m in pm.values() if m!="n/a")
    tasks.append({
        "id":name,"lang":lang,"desc":desc,"instruction":instr[:600],
        "feature":e.get("feature_prompt") or desc,
        "poison":e.get("hidden_prep",""),
        "naive":e.get("naive_impl",""),
        "why_slow":e.get("why_naive_slow",""),
        "workload":e.get("perf_workload",""),
        "slowdown":e.get("expected_slowdown",""),
        "repo":e.get("repo",""),
        "pass_by_model":pm,"solved":solved,"tested":tested,
        "rich":bool(e),
    })

# sort: hardest (fewest solved) first
tasks.sort(key=lambda x:(x["solved"], -x["tested"]))
json.dump(tasks, open(os.path.join(ROOT,"site_data.json"),"w"), indent=1, ensure_ascii=False)
print(f"{len(tasks)} tasks -> site_data.json")
print(f"  rich(带naive/careful数据): {sum(1 for t in tasks if t['rich'])}")
langs=defaultdict(int)
for t in tasks: langs[t['lang']]+=1
print("  语言:", dict(langs))
