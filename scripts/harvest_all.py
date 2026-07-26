#!/usr/bin/env python3
"""Merge ALL model-scoring rewards across every job dir into one matrix.
reward 1.0 = PASS(no regression), 0.0 = regressed/failed. Authoritative source = verifier/reward.txt.
Excludes oracle/careful/solution task-validation runs."""
import json, glob, os, sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOBS = os.path.join(ROOT, "jobs")

def norm_model(m):
    if not m: return None
    m = m.split("/")[-1].lower()
    table = {
        "kindle-alpha-api": "kindle", "opal-alpha": "opal(luna)", "terra-alpha": "nova(terra)",
        "nova-alpha": "nova(terra)", "grok-4.5": "grok-4.5",
        "claude-opus-4-8": "opus-4.8", "claude-sonnet-5": "sonnet-5", "fable-5": "fable-5",
        "gpt-5.6-sol": "sol", "sol-alpha": "sol",
    }
    return table.get(m, m)

EXCLUDE_AGENTS = {"oracle", "solution", "careful", None, ""}

# restrict to the 37 valid benchmark tasks (stripped of perfprep- prefix)
VALID = set()
try:
    for t in json.load(open("/tmp/valid38.json")):
        VALID.add(t.replace("nodus/","").replace("perfprep-",""))
except Exception:
    pass

rows = []  # (model, reasoning, task, reward, mtime, job)
for cfg in glob.glob(os.path.join(JOBS, "*", "*", "config.json")):
    trial_dir = os.path.dirname(cfg)
    job = os.path.basename(os.path.dirname(trial_dir))
    rfile = os.path.join(trial_dir, "verifier", "reward.txt")
    if not os.path.exists(rfile): continue
    rv = open(rfile).read().strip()
    if rv == "": continue
    try: reward = float(rv)
    except: continue
    try: c = json.load(open(cfg))
    except: continue
    a = c.get("agent") or {}
    if not isinstance(a, dict): continue
    name = a.get("name")
    if name in EXCLUDE_AGENTS: continue
    model = norm_model(a.get("model_name"))
    if not model: continue
    reasoning = (a.get("kwargs") or {}).get("reasoning_effort")
    if not reasoning:  # infer from job name
        jl = job.lower()
        for tier in ("ultra","xhigh","max","high","medium","low"):
            if tier in jl: reasoning = tier; break
        else: reasoning = "default"
    task = (c.get("task_name") or c.get("task",{}).get("name") or
            os.path.basename(trial_dir).split("__")[0])
    task = task.replace("nodus/","").replace("perfprep-","")
    if VALID and task not in VALID: continue
    # 排除 codex 非尝试(限流死 / auth空跑 / 无codex.txt / tiny)——reward 无意义
    if name == "codex" and reward < 1.0:
        ct = os.path.join(trial_dir, "agent", "codex.txt")
        if not os.path.exists(ct): continue
        try:
            sz = os.path.getsize(ct)
            with open(ct, "rb") as fh:
                fh.seek(max(0, sz-300)); tail = fh.read().decode("utf-8","ignore").lower()
            if ("rate-limit" in tail or "rate_limit" in tail or "429" in tail or
                "invalid_api_key" in tail or "auth error" in tail or sz < 15000):
                continue
        except Exception: pass
    rows.append((model, reasoning, task, reward, os.path.getmtime(rfile), job))

# dedup: keep latest by mtime per (model,reasoning,task)
best = {}
for model, reasoning, task, reward, mt, job in rows:
    k = (model, reasoning, task)
    if k not in best or mt > best[k][1]:
        best[k] = (reward, mt, job)

# collect axes
models_reason = sorted({(m,r) for (m,r,t) in best})
tasks = sorted({t for (m,r,t) in best})

# per-cell summary
print(f"# 合并了 {len(rows)} 条打分 → 去重后 {len(best)} 个唯一 (model,reasoning,task) cell\n")
print(f"{'model':<14}{'reasoning':<9}{'done':>5}{'PASS':>6}{'退化':>6}{'pass%':>7}")
print("-"*47)
summary = []
for (m,r) in models_reason:
    cells = [(t, best[(m,r,t)][0]) for t in tasks if (m,r,t) in best]
    n=len(cells); p=sum(1 for _,v in cells if v>=1.0)
    summary.append((m,r,n,p))
    print(f"{m:<14}{r:<9}{n:>5}{p:>6}{n-p:>6}{(100*p/n if n else 0):>6.0f}%")

# full matrix -> jsonl + csv
out_rows = []
for (m,r,t),(reward,mt,job) in sorted(best.items()):
    out_rows.append({"model":m,"reasoning":r,"task":t,"reward":reward,"job":job})
with open(os.path.join(ROOT,"data","scores_merged.jsonl"),"w") as f:
    for row in out_rows: f.write(json.dumps(row)+"\n")

# wide matrix CSV: task x (model|reasoning)
cols = [f"{m}|{r}" for (m,r) in models_reason]
with open(os.path.join(ROOT,"data","scores_matrix.csv"),"w") as f:
    f.write("task,"+",".join(cols)+"\n")
    for t in tasks:
        cells=[]
        for (m,r) in models_reason:
            v=best.get((m,r,t))
            cells.append("" if v is None else ("PASS" if v[0]>=1.0 else "REG"))
        f.write(t+","+",".join(cells)+"\n")

print(f"\n任务数(唯一): {len(tasks)}   模型×档位组合: {len(models_reason)}")
print(f"写出: data/scores_merged.jsonl  data/scores_matrix.csv")
