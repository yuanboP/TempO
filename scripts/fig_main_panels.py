"""Publication-style panels: (A) pass rate by model with Wilson CIs + subset breakdown;
(B) time-calibration mirror figure. Okabe-Ito, reference lines, direct labels."""
import json, math, glob, re, collections
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

MC={"sol":"#0072B2","terra":"#009E73","luna":"#D55E00","gpt-5.5":"#CC79A7"}
plt.rcParams.update({"font.size":9,"axes.spines.top":False,"axes.spines.right":False,
                     "axes.grid":True,"grid.alpha":0.22,"axes.grid.axis":"y","figure.dpi":150})

def wilson(k,n,z=1.96):
    if n==0: return 0,0,0
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return p, max(0,c-h), min(1,c+h)

CLEAN15={"celery-gevent-terminate","cement-file-log","cement-generate-vars","composer-search","crystal-pg-codec-lookup","ibis-pyarrow-dataset","jinja-title-brackets","lodash-by-iteratee","okhttp-alpn","pixijs-justify-spaces","redis-client-unblock","shapely-split-endpoint","sphinx-type-alias-xref","svelte-style-directives","vue-stable-scoped-slots"}
BURNED={"vue-stable-scoped-slots","jinja-title-brackets","lodash-by-iteratee","shapely-split-endpoint","svelte-style-directives","sphinx-type-alias-xref"}
rows=json.load(open("data/_tier_sweep.json"))
ok=[r for r in rows if r["verdict"]!="ERROR" and r["rtok"] and r["task"] in CLEAN15 and "plan" not in r["job"]]

fig, axes = plt.subplots(1,2, figsize=(8.2,3.0), gridspec_kw={"width_ratios":[1,1.5]})
# (a) overall medium-tier pass rate per variant
ax=axes[0]
for i,m in enumerate(["sol","terra","luna"]):
    v=[r for r in ok if r["model"].endswith(m) and r["eff"]=="medium"]
    k=sum(1 for r in v if r["verdict"].startswith("PASS"))
    p,lo,hi=wilson(k,len(v))
    ax.bar(i,p,0.58,color=MC[m]); ax.errorbar(i,p,yerr=[[p-lo],[hi-p]],color="#333",capsize=3,lw=1.2)
    ax.text(i,hi+0.03,f"{p:.0%}",ha="center",fontsize=9,fontweight="bold")
    ax.text(i,0.012,f"n={len(v)}",ha="center",fontsize=7,color="white")
ax.axhline(0.30,ls="--",color="#555",lw=1); ax.text(-0.42,0.315,"xhigh tier",fontsize=7,color="#555")
ax.set_xticks(range(3)); ax.set_xticklabels(["sol","terra","luna"]); ax.set_ylim(0,0.75)
ax.set_ylabel("pass rate"); ax.set_title("(a) Medium tier, all 15 tasks",fontsize=9)
# (b) by subset per variant (medium): BURNED-6 vs CLEAN-9; plus post-cutoff bars (luna-max / gpt5.5-med)
ax=axes[1]; W=0.24
subsets=[("recallable (6)",BURNED),("non-recallable (9)",CLEAN15-BURNED)]
for si,(lbl,S) in enumerate(subsets):
    for mi,m in enumerate(["sol","terra","luna"]):
        v=[r for r in ok if r["model"].endswith(m) and r["eff"]=="medium" and r["task"] in S]
        k=sum(1 for r in v if r["verdict"].startswith("PASS"))
        p,lo,hi=wilson(k,len(v))
        x=si+(mi-1)*W
        ax.bar(x,p,W*0.9,color=MC[m],label=m if si==0 else None)
        ax.errorbar(x,p,yerr=[[p-lo],[hi-p]],color="#333",capsize=2.5,lw=1)
# post-cutoff control group bars
c26={"luna":(5,11),"gpt-5.5":(5,11)}
for mi,(m,(k,n)) in enumerate(c26.items()):
    p,lo,hi=wilson(k,n); x=2+(mi-0.5)*W
    ax.bar(x,p,W*0.9,color=MC[m],hatch="//",edgecolor="white")
    ax.errorbar(x,p,yerr=[[p-lo],[hi-p]],color="#333",capsize=2.5,lw=1)
ax.set_xticks([0,1,2]); ax.set_xticklabels(["recallable (6)","non-recallable (9)","post-cutoff (11)\nluna-max / 5.5-med"],fontsize=8)
ax.axhline(0.5,ls=":",color="#bbb",lw=0.8)
ax.set_ylim(0,0.75); ax.legend(fontsize=7.5,loc="upper left")
ax.set_title("(b) By task subset (closed-book gate split)",fontsize=9)
fig.tight_layout(); fig.savefig("paper/figs/main_results_panel.pdf"); fig.savefig("paper/figs/main_results_panel.png"); plt.close(fig)

# ---- Panel B: time calibration mirror ----
cal=json.load(open("data/time_calibration.json"))
fig, axes = plt.subplots(1,2, figsize=(7.6,3.0))
ax=axes[0]
for i,m in enumerate(["sol","luna"]):
    v=[r for r in cal if r.get("model")==m and "est" in r]
    lrs=[r["log_ratio"] for r in v]
    g=math.exp(np.mean(lrs)); se=np.std(lrs,ddof=1)/math.sqrt(len(lrs))
    lo,hi=math.exp(np.mean(lrs)-1.96*se), math.exp(np.mean(lrs)+1.96*se)
    ax.bar(i,g,0.5,color=MC[m]); ax.errorbar(i,g,yerr=[[g-lo],[hi-g]],color="#333",capsize=3,lw=1.2)
    ax.text(i,hi*1.1,f"{g:.1f}×",ha="center",fontsize=10,fontweight="bold")
ax.axhline(1,ls="--",color="#555",lw=1); ax.text(1.35,1.12,"perfect",fontsize=7,color="#555",ha="right")
ax.set_yscale("log"); ax.set_xticks([0,1]); ax.set_xticklabels(["sol","luna"])
ax.set_ylabel("estimate / actual (geometric mean)"); ax.set_title("(a) Self-duration overestimation",fontsize=9)
ax=axes[1]
for i,m in enumerate(["sol","luna"]):
    v=[r for r in cal if r.get("model")==m and "est" in r]
    cov=sum(1 for r in v if r["covered"])/len(v)
    ax.bar(i,cov,0.5,color=MC[m])
    ax.text(i,cov+0.03,f"{cov:.0%}",ha="center",fontsize=10,fontweight="bold")
ax.axhline(0.8,ls="--",color="#D55E00",lw=1.2); ax.text(1.4,0.82,"nominal 80%",fontsize=7.5,color="#D55E00",ha="right")
ax.set_ylim(0,1.0); ax.set_xticks([0,1]); ax.set_xticklabels(["sol","luna"])
ax.set_ylabel("80% interval coverage"); ax.set_title("(b) Interval calibration",fontsize=9)
fig.tight_layout(); fig.savefig("paper/figs/time_calibration_panel.pdf"); fig.savefig("paper/figs/time_calibration_panel.png"); plt.close(fig)
print("panels written")
