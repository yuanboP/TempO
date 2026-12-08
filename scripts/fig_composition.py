"""Figure 1: what the outcome is, by model family and by task.

The claim this figure has to carry is that functional success and cost success
are different quantities, and that the gap between them is not one family's
problem. So both panels show the same three-way split, once regrouped by system
and once by task -- the second panel exists because "every family rots" would
otherwise be read as "every task rots", which is false and matters.

Grid: the 12 tasks every configuration in the paper and every newer model ran,
so the two generations are measured on the same tasks.

    python3 scripts/fig_composition.py   -> paper/figs/composition_pair.pdf
"""
import collections, json, sys

sys.path.insert(0, "scripts")
import figstyle as fs
import matplotlib.pyplot as plt

fs.apply()
SHORT = lambda t: t.replace("perfprep-", "")
ORDER = ["PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)"]

shared = set(json.load(open("data/newmodel_common.json"))["common_in_17"])
cells = []
for r in json.load(open("data/canonical_cell_index.json")):
    if SHORT(r["task"]) in shared:
        cells.append((r["model"], SHORT(r["task"]), r["verdict"], "paper"))
for r in json.load(open("data/newmodel_cells.json")):
    if SHORT(r["task"]) in shared:
        cells.append((r["model"], SHORT(r["task"]), r["verdict"], "new"))

by_model = collections.defaultdict(collections.Counter)
origin = {}
for model, task, v, src in cells:
    by_model[model][v] += 1
    origin[model] = src
by_task = collections.defaultdict(collections.Counter)
for model, task, v, src in cells:
    by_task[task][v] += 1


def share(counter, key):
    n = sum(counter.values())
    return counter[key] / n if n else 0


models = sorted(by_model, key=lambda m: -share(by_model[m], ORDER[0]))
tasks = sorted(by_task, key=lambda t: -share(by_task[t], ORDER[0]))

fig, (ax, bx) = plt.subplots(1, 2, figsize=(fs.FULL, 3.15),
                             gridspec_kw={"width_ratios": [1, 1], "wspace": 0.52})


def stack(axis, keys, counters, labels):
    ys = range(len(keys))
    left = [0.0] * len(keys)
    for v in ORDER:
        vals = [share(counters[k], v) for k in keys]
        # a 2px surface gap between segments, so adjacent fills never merge
        axis.barh(list(ys), vals, left=left, height=0.62,
                  color=fs.VERDICT[v], edgecolor="white", linewidth=0.8)
        for i, (val, l) in enumerate(zip(vals, left)):
            # label only segments wide enough to hold a number
            if val >= 0.11:
                axis.text(l + val / 2, i, f"{val*100:.0f}",
                          ha="center", va="center", fontsize=7,
                          color="white" if v != fs.GREY else "white")
        left = [l + v2 for l, v2 in zip(left, vals)]
    axis.set_yticks(list(ys))
    axis.set_yticklabels(labels)
    axis.set_xlim(0, 1)
    axis.set_xticks([0, .25, .5, .75, 1])
    axis.set_xticklabels(["0", "25", "50", "75", "100%"])
    axis.invert_yaxis()
    fs.bare(axis, keep=("bottom",))
    axis.tick_params(axis="y", length=0)


# -- panel a: by model family. A dagger marks the models added after the
# original grid, so the reader can see the newer ones are not clustered.
# A dagger marks a system added after the original grid. Plain text, not
# mathtext: the mathtext dagger drags in a thin space the serif face has
# no glyph for, and it prints as a box.
labels = [m + (" †" if origin[m] == "new" else "") for m in models]
stack(ax, models, by_model, labels)
ax.set_title("(a) by system", loc="left", pad=14, color=fs.INK)

def short_task(t):
    """Two hyphen-segments name a task here; longer ones overflow the axis."""
    lab = "-".join(t.split("-")[:2])
    return lab if len(lab) <= 20 else lab[:19] + "…"
stack(bx, tasks, by_task, [short_task(t) for t in tasks])
bx.set_title("(b) by task", loc="left", pad=14, color=fs.INK)

handles = [plt.Rectangle((0, 0), 1, 1, color=fs.VERDICT[v]) for v in ORDER]
fs.legend_row(ax, handles, [fs.VERDICT_LABEL[v] for v in ORDER])

fig.text(0.5, -0.045, "share of the 12 shared tasks (%)", ha="center",
         fontsize=8, color=fs.INK2)
fig.savefig("paper/figs/composition_pair.pdf")
print("composition_pair.pdf:", len(models), "systems,", len(tasks), "tasks,",
      len(cells), "cells")
print("  efficient share range:",
      f"{min(share(by_model[m], ORDER[0]) for m in models)*100:.0f}%",
      "-", f"{max(share(by_model[m], ORDER[0]) for m in models)*100:.0f}%")
print("  tasks never rotted:",
      sum(by_task[t]["FAIL(regressed)"] == 0 for t in tasks),
      "| tasks always rotted when correct:",
      sum(by_task[t]["PASS(efficient)"] == 0 for t in tasks))
