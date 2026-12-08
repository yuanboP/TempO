"""Figure: when cost reasoning appears, not whether it appears.

Replaces the Gate 1 / Gate 2 flow box. That box drew three numbers -- 148, 147, 145 --
as a diagram, and the sentence "agents reach the mechanism in 147 of 148 runs and 145
never connect it to cost" says the same thing in one line. A figure should carry what
prose cannot, and here that is the timing.

Among the 199 efficient trajectories, 50 record where cost reasoning first appears.
The ones coded P1 -- reasoned about cost before writing -- do so at a median record of
12. The rest reach it at 36, after the code is on disk. Awareness that arrives after
the first edit arrives too late to change what was written, and the cost-gap side
almost never reaches it at all.

    python3 scripts/fig_when.py            -> paper/figs/when.pdf
"""
import json, os, statistics, sys

sys.path.insert(0, "scripts")
import figstyle as fs
import matplotlib.pyplot as plt

fs.apply()
NAVY, ORANGE, GREY = fs.BLUE, fs.ORANGE, fs.GREY

rows = json.load(open("data/pcode.json"))["primary"]
timed = [r for r in rows if r.get("first_cost_record") is not None]
early = sorted(r["first_cost_record"] for r in timed if r["code"] == "P1")
late = sorted(r["first_cost_record"] for r in timed if r["code"] != "P1")
silent = sum(1 for r in rows if r.get("first_cost_record") is None)

fig, (ax, bx) = plt.subplots(
    1, 2, figsize=(fs.FULL, 2.25),
    gridspec_kw={"width_ratios": [2.4, 1], "wspace": 0.28})

# -- left: where the first cost mention lands, per trajectory
for y, (vals, colour, label) in enumerate(
        ((late, ORANGE, "after writing"), (early, NAVY, "before writing"))):
    jitter = [y + 0.16 * ((i % 5) - 2) / 2 for i in range(len(vals))]
    ax.scatter(vals, jitter, s=14, color=colour, alpha=.8, linewidths=0, zorder=3)
    med = statistics.median(vals)
    ax.plot([med, med], [y - .22, y + .22], color=colour, lw=2, zorder=4)
    ax.annotate(f"median {med:.0f}", (med, y + .30), color=colour,
                fontsize=7.5, ha="center")
ax.set_xscale("log")
ax.set_yticks([0, 1])
ax.set_yticklabels(["after\nwriting", "before\nwriting"], fontsize=8)
ax.set_xlabel("trajectory record of the first cost mention (log)", fontsize=8)
ax.set_ylim(-.6, 1.7)
ax.tick_params(labelsize=7.5)
fs.bare(ax, keep=("bottom",))
ax.tick_params(axis="y", length=0)
ax.grid(axis="x")
ax.set_axisbelow(True)

# -- right: how rare any of this is
bx.bar([0], [silent], color=GREY, width=.6, edgecolor="white", linewidth=0.8)
bx.bar([1], [len(late)], color=ORANGE, width=.6, edgecolor="white", linewidth=0.8)
bx.bar([1], [len(early)], bottom=[len(late)], color=NAVY, width=.6,
       edgecolor="white", linewidth=0.8)
for x, n in ((0, silent), (1, len(timed))):
    bx.annotate(str(n), (x, n + 4), ha="center", fontsize=8)
bx.set_xticks([0, 1])
bx.set_xticklabels(["no cost\nreasoning", "any cost\nreasoning"], fontsize=8)
bx.set_ylabel("efficient trajectories", fontsize=8)
bx.tick_params(labelsize=7.5)
fs.bare(bx, keep=("left", "bottom"))

fig.tight_layout(pad=.4)
os.makedirs("paper/figs", exist_ok=True)
fig.savefig("paper/figs/when.pdf", bbox_inches="tight")
print(f"early n={len(early)} median={statistics.median(early):.0f}; "
      f"late n={len(late)} median={statistics.median(late):.0f}; silent={silent}")
