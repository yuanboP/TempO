#!/usr/bin/env python3
"""Erosion chart v2 — consumes data/scores_v2_latest.jsonl (regraded verdicts + exclusions).
X=pass rate, Y=resilience(100-regressed%). Native scaffolds, Tier-13, styling unchanged."""
import json, os
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RORDER={'low':0,'default':1,'medium':2,'high':3,'xhigh':4,'max':5,'ultra':6}

agg=defaultdict(lambda:{'pass':0,'reg':0,'tot':0})
for line in open(os.path.join(ROOT,'data','scores_v2_latest.jsonl')):
    r=json.loads(line)
    d=agg[(r['model'],r['reasoning'])]
    d['tot']+=1
    if r['verdict']=='PASS': d['pass']+=1
    elif r['verdict']=='REG': d['reg']+=1

# points per model — Y = Resilience = 100 - regressed% (up = better, resists hidden-cost decay)
pts=defaultdict(list)   # model -> [(reasoning, pass%, resilience%, n)]
for (m,r),d in agg.items():
    if d['tot']<3: continue   # skip tiny cells
    if m=='Grok-4.5' and r=='default': continue   # grok default 档已关闭
    pts[m].append((r, 100*d['pass']/d['tot'], 100-100*d['reg']/d['tot'], d['tot']))
for m in pts: pts[m].sort(key=lambda x:RORDER.get(x[0],9))

COLOR={'GPT-5.6 Sol':'#12235f','GPT-5.6 Terra':'#5a7fd6','GPT-5.6 Luna':'#a9c6f5',
       'Grok-4.5':'#c22e6e','Claude Opus 4.8':'#f4915c','Claude Sonnet 5':'#7a3b1a',
       'Claude Fable 5':'#1f7a5c','Claude Opus 5':'#63b995'}
SHAPE={'Claude Opus 4.8':'sq','Claude Sonnet 5':'sq'}  # else circle

# canvas
W,H=1000,680; L,Rt,T,B=110,760,120,560
XMAX=60; YMIN,YMAX=40,100   # pass 0-60%, resilience 40-100% (up=better)
def sx(p): return L+(p/XMAX)*(Rt-L)
def sy(e): return B-((e-YMIN)/(YMAX-YMIN))*(B-T)

s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="Helvetica,Arial,sans-serif">']
s.append(f'<rect width="{W}" height="{H}" fill="white"/>')
s.append(f'<text x="{L}" y="60" font-size="30" font-weight="700" fill="#111">TempO — Resilience vs Pass Rate</text>')
s.append(f'<text x="{L}" y="88" font-size="15" fill="#888">native scaffolds only · resilience = 100 − FAIL(regressed) share · lines connect reasoning tiers</text>')
# ideal-zone hint (top-right = high pass, high resilience)
s.append(f'<text x="{Rt-10}" y="{T+22}" font-size="14" fill="#bbb" text-anchor="end" font-style="italic">ideal: high pass, high resilience ↗</text>')
# gridlines + axis labels
for gx in range(0,XMAX+1,10):
    x=sx(gx); s.append(f'<line x1="{x}" y1="{T}" x2="{x}" y2="{B}" stroke="#eee"/>')
    s.append(f'<text x="{x}" y="{B+26}" font-size="14" fill="#555" text-anchor="middle">{gx}%</text>')
for gy in range(YMIN,YMAX+1,10):
    y=sy(gy); s.append(f'<line x1="{L}" y1="{y}" x2="{Rt}" y2="{y}" stroke="#eee"/>')
    s.append(f'<text x="{L-12}" y="{y+5}" font-size="14" fill="#555" text-anchor="end">{gy}%</text>')
s.append(f'<line x1="{L}" y1="{T}" x2="{L}" y2="{B}" stroke="#333" stroke-width="1.5"/>')
s.append(f'<line x1="{L}" y1="{B}" x2="{Rt}" y2="{B}" stroke="#333" stroke-width="1.5"/>')
s.append(f'<text x="{(L+Rt)/2}" y="{B+52}" font-size="17" fill="#222" text-anchor="middle">Pass rate  →  (higher = better)</text>')
s.append(f'<text x="35" y="{(T+B)/2}" font-size="17" fill="#222" text-anchor="middle" transform="rotate(-90 35 {(T+B)/2})">Resilience (%)  →  higher = better</text>')

def marker(x,y,c,shape):
    if shape=='sq': return f'<rect x="{x-7}" y="{y-7}" width="14" height="14" fill="{c}"/>'
    return f'<circle cx="{x}" cy="{y}" r="8" fill="{c}"/>'

# lines + points
for m,ps in pts.items():
    c=COLOR.get(m,'#999'); sh=SHAPE.get(m,'ci')
    if len(ps)>1:
        path=' '.join(f'{"M" if i==0 else "L"} {sx(p[1]):.1f} {sy(p[2]):.1f}' for i,p in enumerate(ps))
        s.append(f'<path d="{path}" fill="none" stroke="{c}" stroke-width="2.5" opacity="0.85"/>')
    for r,pr,er,n in ps:
        x,y=sx(pr),sy(er); s.append(marker(x,y,c,sh))
        s.append(f'<text x="{x+11}" y="{y+4}" font-size="11" fill="{c}">{r}</text>')

# legend (bottom-right, clear of data cluster on the left)
present=[k for k in COLOR if k in pts]
lx=Rt-210; ly=B-24-(len(present)-1)*26
for i,m in enumerate(present):
    yy=ly+i*26; c=COLOR[m]
    s.append(marker(lx,yy,c,SHAPE.get(m,'ci')))
    s.append(f'<text x="{lx+16}" y="{yy+5}" font-size="15" fill="#222">{m}</text>')

s.append('</svg>')
open(os.path.join(ROOT,'erosion_chart_v2.svg'),'w').write('\n'.join(s))
print('写出 erosion_chart_v2.svg')
print('数据点:')
for m,ps in pts.items():
    for r,pr,er,n in ps: print(f'  {m:<16} {r:<8} pass={pr:.0f}% 腐化={er:.0f}% n={n}')
