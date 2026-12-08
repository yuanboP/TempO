"""Figure: tasks mined after the grid was fixed are harder, not easier.

The obvious objection to an outcome-conditioned challenge set is that its rates
are an artefact of selection: tasks were kept because some model failed them, so
of course models fail them. The test is to mine a fresh set against different
models and run it on systems that had no part in either selection. If selection
were inflating the numbers, the fresh set should be easier.

A slope chart, because the claim is about direction within each configuration,
not about two averages: ten lines, and whether any of them goes the other way is
the whole result.

    python3 scripts/fig_heldout.py   -> paper/figs/heldout.pdf
"""
import json, sys

sys.path.insert(0, "scripts")
import figstyle as fs
import matplotlib.pyplot as plt

fs.apply()
rows = [r for r in json.load(open("data/heldout_vs_shared.json"))
        if r["rot_shared"] is not None and r["rot_held"] is not None]
rows.sort(key=lambda r: r["rot_shared"])

fig, ax = plt.subplots(figsize=(fs.COL, 2.6))
x0, x1 = 0, 1
for r in rows:
    a, b = r["rot_shared"] * 100, r["rot_held"] * 100
    ax.plot([x0, x1], [a, b], color=fs.ORANGE, alpha=.55, linewidth=1.2,
            solid_capstyle="round", zorder=2)
    # a 2px surface ring keeps overlapping endpoints readable
    ax.plot([x0, x1], [a, b], "o", color=fs.ORANGE, markersize=4.2,
            markeredgecolor="white", markeredgewidth=0.9, zorder=3)

# pooled endpoints, drawn heavier so the summary is visible through the lines
pa = sum(r["shared"][1] for r in rows) / sum(r["shared"][0] + r["shared"][1] for r in rows)
pb = sum(r["held"][1] for r in rows) / sum(r["held"][0] + r["held"][1] for r in rows)
ax.plot([x0, x1], [pa * 100, pb * 100], color=fs.INK, linewidth=2.2, zorder=4)
ax.plot([x0, x1], [pa * 100, pb * 100], "o", color=fs.INK, markersize=5.5,
        markeredgecolor="white", markeredgewidth=1.0, zorder=5)
ax.annotate(f"pooled {pa*100:.0f}%", (x0, pa * 100), xytext=(-6, 0),
            textcoords="offset points", ha="right", va="center",
            fontsize=7.5, color=fs.INK)
ax.annotate(f"{pb*100:.0f}%", (x1, pb * 100), xytext=(6, 0),
            textcoords="offset points", ha="left", va="center",
            fontsize=7.5, color=fs.INK)

ax.set_xlim(-0.42, 1.42)
ax.set_xticks([x0, x1])
ax.set_xticklabels(["12 tasks from\nthe scored set", "7 tasks mined\nafterwards"])
ax.set_ylabel("rot among correct solutions (%)")
ax.set_ylim(0, 100)
ax.set_yticks([0, 25, 50, 75, 100])
ax.grid(axis="y", zorder=0)
ax.set_axisbelow(True)
fs.bare(ax, keep=("left",))
ax.tick_params(axis="x", length=0)

fig.savefig("paper/figs/heldout.pdf")
up = sum(r["rot_held"] > r["rot_shared"] for r in rows)
print(f"heldout.pdf: {len(rows)} configurations, {up} rot more on the newer tasks; "
      f"pooled {pa*100:.0f}% -> {pb*100:.0f}%")
