"""Figure: raising effort helps a little, on most ladders, and never enough.

Two pooled rot rates per ladder step hide what a step does. Each step is counted
task by task instead: how many tasks improve, how many degrade. A diverging bar
shows both at once, so a step with 6 up and 2 down does not read like one with
4 up and 0 down.

    python3 scripts/fig_tier.py   -> paper/figs/tier.pdf
"""
import json, sys

sys.path.insert(0, "scripts")
import figstyle as fs
import matplotlib.pyplot as plt

fs.apply()
d = json.load(open("data/tier_paired_canonical.json"))
steps = sorted(d["steps"], key=lambda s: (s["higher_better"] - s["lower_better"]))

fig, ax = plt.subplots(figsize=(fs.COL, 3.3))
ys = range(len(steps))
for i, s in enumerate(steps):
    ax.barh(i, s["higher_better"], height=0.6, color=fs.BLUE,
            edgecolor="white", linewidth=0.8)
    ax.barh(i, -s["lower_better"], height=0.6, color=fs.ORANGE,
            edgecolor="white", linewidth=0.8)

ax.axvline(0, color=fs.RULE, linewidth=0.8, zorder=1)
ax.set_yticks(list(ys))
# "to" rather than an arrow: the serif face the paper uses has no arrow glyph
# and prints a box in its place.
ax.set_yticklabels([f"{s['model']}  {s['base']} to {s['higher']}" for s in steps])
ax.set_xlim(-5.5, 8.5)
ax.set_xticks([-4, -2, 0, 2, 4, 6, 8])
ax.set_xticklabels(["4", "2", "0", "2", "4", "6", "8"])
ax.set_xlabel("tasks whose verdict changed")
fs.bare(ax, keep=("bottom",))
ax.tick_params(axis="y", length=0)

handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (fs.ORANGE, fs.BLUE)]
fs.legend_row(ax, handles, ["lower tier better", "higher tier better"])

fig.savefig("paper/figs/tier.pdf")
b = d["by_step"]; t = d["by_task"]; r = d["rot_on_shared_correct"]
print(f"tier.pdf: {len(steps)} steps; by step {b['higher_better']}/{b['lower_better']}/"
      f"{b['tie']} p={b['p']}; by task {t['higher_better']}/{t['lower_better']} "
      f"p={t['p']}; rot {r['base']}/{r['n']} -> {r['higher']}/{r['n']}")
