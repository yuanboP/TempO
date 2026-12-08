"""Figure: the graded quantity does not move; the clock does.

This is the argument for counting events instead of timing them, and it is worth
a figure because the two distributions are not close. Same oracle, same applied
reference, five repeats: the counted metric is identical every time, while the
wall clock of those very same runs spreads by tens of percent.

A strip of the per-task wall-clock spread, with the counted metric shown as the
degenerate distribution it is -- a single line at zero.

    python3 scripts/fig_determinism.py   -> paper/figs/determinism.pdf
"""
import json, statistics, sys

sys.path.insert(0, "scripts")
import figstyle as fs
import matplotlib.pyplot as plt

fs.apply()
d = json.load(open("data/determinism.json"))
rows = [v for v in d.values() if "wall_spread_pct" in v and v["wall_spread_pct"]]
spread = sorted(r["wall_spread_pct"] for r in rows)
stable = sum(r.get("metric_lines_stable", False) for r in rows)

fig, ax = plt.subplots(figsize=(fs.COL, 1.85))

# wall clock: one dot per task, jittered into a strip
ys = [1 + 0.17 * ((i % 7) - 3) / 3 for i in range(len(spread))]
ax.scatter(spread, ys, s=9, color=fs.ORANGE, alpha=.55, linewidths=0, zorder=3)
med = statistics.median(spread)
ax.plot([med, med], [1 - .28, 1 + .28], color=fs.ORANGE, linewidth=2, zorder=4)
ax.annotate(f"median {med:.0f}%", (med, 1 + .34), ha="center", fontsize=7.5,
            color=fs.INK)

# counted metric: every task at exactly zero
ax.scatter([0] * len(rows), [0] * len(rows), s=9, color=fs.BLUE, alpha=.55,
           linewidths=0, zorder=3)
ax.plot([0, 0], [-.28, .28], color=fs.BLUE, linewidth=2, zorder=4)
ax.annotate(f"all {stable} identical", (0, .34), ha="left", fontsize=7.5,
            color=fs.INK)

ax.set_yticks([0, 1])
ax.set_yticklabels(["counted\nmetric", "wall\nclock"])
ax.set_ylim(-.55, 1.75)
ax.set_xlim(-4, max(spread) * 1.04)
ax.set_xlabel("spread across five repeats of the same run (%)")
ax.grid(axis="x", zorder=0)
ax.set_axisbelow(True)
fs.bare(ax, keep=("bottom",))
ax.tick_params(axis="y", length=0)

fig.savefig("paper/figs/determinism.pdf")
print(f"determinism.pdf: {len(rows)} tasks x 5 repeats; counted metric stable on "
      f"{stable}; wall-clock median spread {med:.0f}%, max {max(spread):.0f}%")
