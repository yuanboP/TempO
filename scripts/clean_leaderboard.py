#!/usr/bin/env python3
"""最终干净榜:仅区分性任务、按(模型×reasoning档)细分(档位=不同模型,不跨档聚合)、
pass@any跨重复、排限流假失败。scaffold随档标注。"""
import json, glob, os
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VALID = set(json.load(open("/tmp/valid_bench.json")))
def norm(m):
    m=(m or '').split('/')[-1].lower()
    return {'kindle-alpha-api':'kindle','opal-alpha':'opal','nova-alpha':'nova','terra-alpha':'nova',
            'grok-4.5':'grok','claude-opus-4-8':'opus','claude-sonnet-5':'sonnet'}.get(m)
EXCL={'oracle','solution','careful',None,''}

# (model, tier, scaffold, task) -> [rewards]
runs=defaultdict(list); seen=set()
for cfg in glob.glob(os.path.join(ROOT,'jobs','*','*','config.json')):
    td=os.path.dirname(cfg)
    if td in seen: continue
    seen.add(td)
    job=os.path.basename(os.path.dirname(td))
    if 'nudge' in job.lower(): continue   # 提示词实验,非标准条件,排除出正式榜
    rf=td+'/verifier/reward.txt'
    if not os.path.exists(rf): continue
    v=open(rf).read().strip()
    if v=='': continue
    r=float(v); a=json.load(open(cfg)).get('agent') or {}
    if not isinstance(a,dict) or a.get('name') in EXCL: continue
    m=norm(a.get('model_name'))
    if not m: continue
    # codex 非尝试过滤:限流死 / auth空跑 / 无codex.txt / tiny(未真跑,reward无意义)
    if a.get('name')=='codex' and r<1.0:
        ct=td+'/agent/codex.txt'
        if not os.path.exists(ct): continue
        try:
            sz=os.path.getsize(ct)
            with open(ct,'rb') as fh: fh.seek(max(0,sz-300)); tl=fh.read().decode('utf-8','ignore').lower()
            if ('rate-limit' in tl or 'rate_limit' in tl or '429' in tl or
                'invalid_api_key' in tl or 'auth error' in tl or sz<15000): continue
        except: pass
    t=os.path.basename(td).split('__')[0].replace('perfprep-','')
    if t not in VALID: continue
    sc=a.get('name')
    tier=(a.get('kwargs') or {}).get('reasoning_effort') or 'default'
    scaf='grok-build' if sc=='grok-build' else ('codex' if sc=='codex' else 'terminus')
    runs[(m,tier,scaf,t)].append(r)

# 汇成 (model,tier,scaffold) -> {task: pass@any}
cell=defaultdict(dict)
for (m,tier,scaf,t),vs in runs.items():
    cell[(m,tier,scaf)][t]=1 if any(x>=1.0 for x in vs) else 0

print("="*62)
print("  TempO 干净榜 — 区分性任务 · 按(模型×reasoning档)细分")
print("  档位=不同能力层,不跨档聚合 · pass@any · 排限流假失败")
print("="*62)
print(f"\n{'模型×档 (scaffold)':<30}{'pass@any':>10}{'覆盖':>7}")
print("-"*47)
rows=[]
for (m,tier,scaf),d in cell.items():
    p=sum(d.values()); n=len(d)
    rows.append((m,tier,scaf,p,n))
# 排序:通过率降序
for m,tier,scaf,p,n in sorted(rows,key=lambda x:-(x[3]/max(x[4],1))):
    label=f"{m}-{tier} ({scaf})"
    print(f"{label:<30}{p:>4}/{n:<4}{100*p//n if n else 0:>5}%")

print("\n# lodash-by-iteratee 各档谁做出(你关心的):")
for (m,tier,scaf),d in sorted(cell.items()):
    if 'lodash-by-iteratee' in d:
        print(f"  {m}-{tier} ({scaf}): {'✅PASS' if d['lodash-by-iteratee'] else 'reg'}")

print("\n# 每档独家攻破(只有该 模型×档 解出的题):")
allpass=defaultdict(set)
for (m,tier,scaf),d in cell.items():
    for t,ok in d.items():
        if ok: allpass[t].add(f"{m}-{tier}")
for t,who in sorted(allpass.items()):
    if len(who)==1: print(f"  🏆 {t:<30} 仅 {list(who)[0]}")

# ---- medium vs 最高推理 配对对比 ----
# 合并同(model,tier)跨scaffold的 pass@any
mt=defaultdict(dict)  # (model,tier)->{task:passany}
for (m,tier,scaf),d in cell.items():
    for t,ok in d.items():
        mt[(m,tier)][t]=max(mt[(m,tier)].get(t,0),ok)
MED ={'kindle':'medium','nova':'medium','opal':'medium','grok':'medium','opus':'default','sonnet':'default'}
HIGH={'kindle':'ultra','nova':'ultra','opal':'ultra','grok':'high','opus':'high','sonnet':'high'}
print("\n"+"="*62)
print("  medium vs 最高推理 — 配对(同题都跑过)· pass@any")
print("="*62)
print(f"{'模型':<8}{'配对题':>7}{'medium过':>9}{'最高档过':>10}   flips")
print("-"*56)
tm=th=tn=0
for m in ['kindle','nova','opal','grok','opus','sonnet']:
    md=mt.get((m,MED[m]),{}); hd=mt.get((m,HIGH[m]),{})
    shared=set(md)&set(hd)
    pm=sum(md[t] for t in shared); ph=sum(hd[t] for t in shared)
    up=[t for t in shared if hd[t] and not md[t]]
    dn=[t for t in shared if md[t] and not hd[t]]
    tm+=pm; th+=ph; tn+=len(shared)
    print(f"{m:<8}{len(shared):>7}{pm:>9}{ph:>10}   ↑{len(up)} ↓{len(dn)}  {MED[m]}vs{HIGH[m]}")
print("-"*56)
print(f"{'合计':<8}{tn:>7}{tm:>9}{th:>10}   medium {tm} vs 最高 {th}")
print("\n注:kindle/nova/opal 的 medium=terminus、最高(ultra)=codex,含 scaffold confound;")
print("    grok medium/high 同为 grok-build;opus/sonnet default/high 同为 terminus(此三家可干净比 reasoning)。")
