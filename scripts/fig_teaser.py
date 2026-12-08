"""Teaser: what a functional benchmark scores, and what survives a budget.

One claim, readable before the caption: on the same patches, counting any
working solution as success puts every system high, and also requiring the
cost budget drops all of them a long way. A dumbbell rather than two bars --
the quantity that matters is the fall, and a dumbbell draws the fall itself
instead of asking the reader to subtract two bar heights.

Grid: the 12 tasks every configuration in the paper ran, pooled by family.

    python3 scripts/fig_teaser.py   -> paper/figs/teaser.pdf
"""
import collections, json, sys

sys.path.insert(0, "scripts")
import figstyle as fs
import matplotlib.pyplot as plt

fs.apply()
SHORT = lambda t: t.replace("perfprep-", "")
shared = set(json.load(open("data/newmodel_common.json"))["common_in_17"])

cells = collections.defaultdict(collections.Counter)
origin = {}
for r in json.load(open("data/canonical_cell_index.json")):
    if SHORT(r["task"]) in shared:
        cells[r["model"]][r["verdict"]] += 1
        origin[r["model"]] = "paper"
for r in json.load(open("data/newmodel_cells.json")):
    if SHORT(r["task"]) in shared:
        cells[r["model"]][r["verdict"]] += 1
        origin[r["model"]] = "new"

rows = []
for m, c in cells.items():
    n = sum(c.values())
    func = (c["PASS(efficient)"] + c["FAIL(regressed)"]) / n
    eff = c["PASS(efficient)"] / n
    rows.append((m, func, eff))
rows.sort(key=lambda r: r[1])          # by what a functional benchmark reports

fig, ax = plt.subplots(figsize=(fs.COL, 2.75))
for i, (m, func, eff) in enumerate(rows):
    # the fall is the subject of the figure, so it is the heaviest mark
    ax.plot([eff * 100, func * 100], [i, i], color=fs.ORANGE, linewidth=2.6,
            solid_capstyle="butt", zorder=2, alpha=.9)
    ax.plot(func * 100, i, "o", color=fs.GREY, markersize=5.2,
            markeredgecolor="white", markeredgewidth=1.0, zorder=3)
    ax.plot(eff * 100, i, "o", color=fs.BLUE, markersize=5.2,
            markeredgecolor="white", markeredgewidth=1.0, zorder=4)

ax.set_yticks(range(len(rows)))
ax.set_yticklabels([m + (" †" if origin[m] == "new" else "") for m, _, _ in rows])
ax.set_xlim(0, 100)
ax.set_xticks([0, 25, 50, 75, 100])
ax.set_xticklabels(["0", "25", "50", "75", "100%"])
ax.set_xlabel("share of tasks solved")
ax.grid(axis="x", zorder=0)
ax.set_axisbelow(True)
fs.bare(ax, keep=("bottom",))
ax.tick_params(axis="y", length=0)

# Label the two ends once, above the plot, instead of a legend box.
top = len(rows) - 1
ax.annotate("functionally correct", (rows[top][1] * 100, top + 0.75),
            xytext=(2, 0), textcoords="offset points", fontsize=7.5,
            color=fs.INK2, ha="left", va="center")
ax.annotate("also within budget", (rows[top][2] * 100, top + 0.75),
            xytext=(-2, 0), textcoords="offset points", fontsize=7.5,
            color=fs.BLUE, ha="right", va="center")
ax.set_ylim(-0.8, len(rows) + 0.3)

pf = sum(c["PASS(efficient)"] + c["FAIL(regressed)"] for c in cells.values())
pe = sum(c["PASS(efficient)"] for c in cells.values())
tot = sum(sum(c.values()) for c in cells.values())
fig.savefig("paper/figs/teaser.pdf")
print(f"teaser.pdf: {len(rows)} families, {tot} cells; "
      f"functional {100*pf/tot:.0f}% -> efficient {100*pe/tot:.0f}%")
print("  per-family fall:",
      f"{min((f-e)*100 for _, f, e in rows):.0f}-{max((f-e)*100 for _, f, e in rows):.0f} points")
