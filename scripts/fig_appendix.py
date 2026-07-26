"""Paper/appendix figures from forensics INDEX + tier sweep.
Outputs PDF+PNG into paper/figs/. Okabe-Ito CVD-safe palette, fixed assignment.
"""
import json, collections
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

FIGS = "paper/figs"
# fixed categorical assignments (Okabe-Ito)
TIER_C = {"medium":"#0072B2","high":"#56B4E9","xhigh":"#009E73","ultra":"#E69F00","max":"#D55E00"}
CLS_C  = {"blind":"#D55E00","blind-failed":"#D55E00","partial":"#E69F00","aware-failed":"#CC79A7",
          "aware-passed":"#009E73","blind-passed":"#56B4E9","timeout-inconclusive":"#999999"}
plt.rcParams.update({"font.size":9,"axes.spines.top":False,"axes.spines.right":False,
                     "axes.grid":True,"grid.alpha":0.25,"grid.linewidth":0.5,"figure.dpi":150})

idx = json.load(open("data/appendix_forensics/INDEX.json"))
sweep = json.load(open("data/_tier_sweep.json"))
CLEAN15 = sorted({t["task"] for t in idx})
ORDER = ["medium","high","ultra","xhigh","max"]

# ---------- F3: awareness map (appendix centerpiece) ----------
fig, ax = plt.subplots(figsize=(7.2, 6.4))
tiers3 = ["medium","xhigh","max"]
ylabels = []
for i, t in enumerate(sorted(CLEAN15, reverse=True)):
    rec = next(r for r in idx if r["task"]==t)
    ylabels.append(t)
    for j, tier in enumerate(tiers3):
        d = rec["tiers"].get(tier)
        if not d: continue
        y = i + (j-1)*0.22
        frac = d.get("first_awareness_frac")
        cls = d["classification"]
        passed = "passed" in cls
        if frac is None:
            ax.plot([-0.06],[y], marker="x", ms=6, color=CLS_C.get(cls,"#999"), mew=1.6, ls="")
        else:
            ax.plot([frac],[y], marker="o" if passed else "s", ms=6.5,
                    color=CLS_C.get(cls,"#999"), mec="white", mew=0.6, ls="")
        ax.plot([0,1],[y,y], color="#000", alpha=0.04, lw=3, zorder=0)
ax.set_yticks(range(len(ylabels))); ax.set_yticklabels(ylabels, fontsize=8)
ax.set_xlim(-0.12, 1.02); ax.set_xlabel("Position of first performance-awareness signal in trajectory (fraction of items)")
ax.axvline(0, color="#888", lw=0.6)
ax.text(-0.06, -0.9, "never\n(blind)", ha="center", fontsize=7, color="#666")
from matplotlib.lines import Line2D
leg = [Line2D([0],[0],marker="o",ls="",color=CLS_C["aware-passed"],label="aware → passed"),
       Line2D([0],[0],marker="s",ls="",color=CLS_C["aware-failed"],label="aware → failed"),
       Line2D([0],[0],marker="s",ls="",color=CLS_C["partial"],label="partial (wrong axis)"),
       Line2D([0],[0],marker="x",ls="",color=CLS_C["blind"],label="blind (no signal)"),
       Line2D([0],[0],marker="o",ls="",color=CLS_C["blind-passed"],label="blind-passed (free ride)"),
       Line2D([0],[0],marker="s",ls="",color="#999999",label="timeout-inconclusive")]
ax.legend(handles=leg, loc="lower right", fontsize=7.5, framealpha=0.95)
# tier offset annotation
ax.set_title("First awareness signal by task × tier (terra; per task rows: max / xhigh / medium)", fontsize=9)
fig.tight_layout(); fig.savefig(f"{FIGS}/awareness_map.pdf"); fig.savefig(f"{FIGS}/awareness_map.png"); plt.close(fig)

# ---------- F1: failure composition by tier (clean15, pooled 3 models) ----------
ok = [r for r in sweep if r["verdict"]!="ERROR" and r["rtok"] and r["task"] in CLEAN15]
fig, ax = plt.subplots(figsize=(4.6,3.0))
xs = np.arange(len(ORDER)); width=0.62
for i,e in enumerate(ORDER):
    v=[r for r in ok if r["eff"]==e]; n=len(v)
    if not n: continue
    p=sum(1 for r in v if r["verdict"].startswith("PASS"))/n
    reg=sum(1 for r in v if r["verdict"]=="FAIL(regressed)")/n
    fun=sum(1 for r in v if r["verdict"].startswith("FAIL") and "regress" not in r["verdict"])/n
    oth=1-p-reg-fun
    bottom=0
    for val,c,lbl in [(p,"#009E73","pass"),(reg,"#D55E00","regressed"),(fun,"#E69F00","functional fail"),(oth,"#BBBBBB","other")]:
        ax.bar(i, val, width, bottom=bottom, color=c, edgecolor="white", linewidth=1.2,
               label=lbl if i==0 else None)
        if val>0.06: ax.text(i, bottom+val/2, f"{val:.0%}", ha="center", va="center", fontsize=7, color="white")
        bottom+=val
    ax.text(i, 1.03, f"n={n}", ha="center", fontsize=6.5, color="#666")
ax.set_xticks(xs); ax.set_xticklabels(ORDER); ax.set_ylim(0,1.1)
ax.set_ylabel("share of trials"); ax.set_title("Outcome composition by reasoning tier (clean15, 3 models pooled)", fontsize=8.5)
ax.legend(fontsize=7, loc="upper left", bbox_to_anchor=(1.0,1.0))
fig.tight_layout(); fig.savefig(f"{FIGS}/fail_composition.pdf"); fig.savefig(f"{FIGS}/fail_composition.png"); plt.close(fig)

# ---------- F2: pass rate vs measured reasoning tokens ----------
fig, ax = plt.subplots(figsize=(4.8,3.2))
BINS = [0,1500,3000,6000,10000,16000,30000,60000]
for m,c,lbl in [("gpt-5.6-sol","#0072B2","sol"),("gpt-5.6-terra","#009E73","terra"),("gpt-5.6-luna","#D55E00","luna")]:
    v=[r for r in ok if r["model"]==m]
    xs_, ys_, ns_ = [],[],[]
    for lo,hi in zip(BINS[:-1],BINS[1:]):
        b=[r for r in v if lo<=r["rtok"]<hi]
        if len(b)>=8:
            xs_.append(np.median([r["rtok"] for r in b]))
            ys_.append(sum(1 for r in b if r["verdict"].startswith("PASS"))/len(b))
            ns_.append(len(b))
    ax.plot(xs_, ys_, marker="o", ms=4.5, lw=1.8, color=c, label=lbl)
ax.set_xscale("log"); ax.set_xlabel("measured reasoning tokens per trial (log)"); ax.set_ylabel("pass rate")
ax.set_title("Pass rate vs actual reasoning tokens (clean15; bins with n≥8)", fontsize=8.5)
ax.legend(fontsize=7.5)
fig.tight_layout(); fig.savefig(f"{FIGS}/pass_vs_tokens.pdf"); fig.savefig(f"{FIGS}/pass_vs_tokens.png"); plt.close(fig)

# ---------- F4: trigger + channel distributions ----------
fig, axes = plt.subplots(1,2, figsize=(6.4,2.6))
trig=collections.Counter(); chan=collections.Counter()
for t in idx:
    for tier,d in t["tiers"].items():
        if d.get("trigger") and d["trigger"]!="none": trig[d["trigger"]]+=1
        if d.get("first_channel") and d["first_channel"]!="none": chan[d["first_channel"]]+=1
for ax_,cnt,title in [(axes[0],trig,"What triggers awareness"),(axes[1],chan,"Channel of first signal")]:
    keys=sorted(cnt, key=cnt.get)
    ax_.barh(range(len(keys)), [cnt[k] for k in keys], color="#0072B2", height=0.55)
    for i,k in enumerate(keys): ax_.text(cnt[k]+0.3,i,str(cnt[k]),va="center",fontsize=8)
    ax_.set_yticks(range(len(keys))); ax_.set_yticklabels(keys, fontsize=8)
    ax_.set_title(title+f"  (n={sum(cnt.values())} aware trajectories)", fontsize=8)
    ax_.set_xlim(0, max(cnt.values())*1.25)
fig.tight_layout(); fig.savefig(f"{FIGS}/awareness_triggers.pdf"); fig.savefig(f"{FIGS}/awareness_triggers.png"); plt.close(fig)

# ---------- F5: outcome matrix (tasks × tier, terra) ----------
fig, ax = plt.subplots(figsize=(4.6,6.0))
VC = {"pass":"#009E73","regressed":"#D55E00","functional":"#E69F00","timeout":"#999999","na":"#EEEEEE"}
tasks_sorted = sorted(CLEAN15, reverse=True)
for i,t in enumerate(tasks_sorted):
    rec = next(r for r in idx if r["task"]==t)
    for j,tier in enumerate(tiers3):
        d = rec["tiers"].get(tier)
        if not d: k="na"
        else:
            v=d["verdict"]
            k = "pass" if v.startswith("PASS") else ("regressed" if "regress" in v else ("timeout" if "imeout" in d["classification"] else "functional"))
        ax.add_patch(plt.Rectangle((j+0.05,i+0.05),0.9,0.9,color=VC[k]))
ax.set_xlim(0,3); ax.set_ylim(0,len(tasks_sorted))
ax.set_xticks([0.5,1.5,2.5]); ax.set_xticklabels(tiers3)
ax.set_yticks([i+0.5 for i in range(len(tasks_sorted))]); ax.set_yticklabels(tasks_sorted, fontsize=8)
ax.grid(False)
import matplotlib.patches as mp
ax.legend(handles=[mp.Patch(color=VC[k],label=l) for k,l in
    [("pass","PASS(efficient)"),("regressed","FAIL(regressed)"),("functional","FAIL(functional)"),("timeout","timeout")]],
    fontsize=7, loc="lower right", framealpha=0.95)
ax.set_title("Verdict matrix, gpt-5.6-terra (single representative trial)", fontsize=8.5)
fig.tight_layout(); fig.savefig(f"{FIGS}/verdict_matrix.pdf"); fig.savefig(f"{FIGS}/verdict_matrix.png"); plt.close(fig)

print("figures written to", FIGS)
