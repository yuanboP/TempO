"""Naming the invariant: outcome composition per configuration, and pooled.

Replaces a hand-made PNG. Every number here is read from the released cells, so
the figure cannot drift from the table the way a drawn one can.

Stacked composition rather than pass counts: the story is that the orange band
collapses while a narrower grey band appears in its place, which a bar of passes
would hide.
"""
import json
import sys
from math import comb

sys.path.insert(0, 'scripts')
import figstyle as fs
import matplotlib.pyplot as plt
from ablation_localized import ARMS, baseline, treated

fs.apply()
BLUE, ORANGE, GREY = fs.BLUE, fs.ORANGE, fs.GREY
# The task list comes from the released index, not from pool24_map.tasks():
# that path rebuilds the pool from raw trial directories, 97 of which are
# symlinks to an external volume. The index is the published record and needs
# no drive mounted.
tasks = sorted({r["task"] for r in json.load(open("data/canonical_cell_index.json"))})
base = baseline(tasks)

rows, tot = [], {k: 0 for k in ('bP', 'bR', 'bC', 'tP', 'tR', 'tC', 'up', 'dn', 'n')}
for model, tier, job in ARMS:
    b, t = base[(model, tier)], treated(job, tasks)
    pair = [x for x in tasks if x in b and x in t]
    c = lambda d, k: sum(1 for x in pair if d[x] == k)
    counts = (c(b, 'P'), c(b, 'R'), c(b, 'C'), c(t, 'P'), c(t, 'R'), c(t, 'C'))
    rows.append((f'{model} / {tier}', len(pair)) + counts)
    for k, v in zip(('bP', 'bR', 'bC', 'tP', 'tR', 'tC'), counts):
        tot[k] += v
    tot['up'] += sum(1 for x in pair if b[x] != 'P' and t[x] == 'P')
    tot['dn'] += sum(1 for x in pair if b[x] == 'P' and t[x] != 'P')
    tot['n'] += len(pair)

nz = tot['up'] + tot['dn']
pval = min(1.0, 2 * sum(comb(nz, i) for i in range(tot['up'], nz + 1)) / 2 ** nz)
rot = lambda p, r: r / (p + r) if p + r else 0

fig, axes = plt.subplots(len(rows), 1, figsize=(3.35, 0.78 * len(rows) + 0.75),
                         sharex=True)
for ax, (title, n, bP, bR, bC, tP, tR, tC) in zip(axes, rows):
    for i, (P_, R_, C_) in enumerate(((bP, bR, bC), (tP, tR, tC))):
        left = 0
        for val, col in ((P_, BLUE), (R_, ORANGE), (C_, GREY)):
            ax.barh(i, val / n, left=left, height=0.58, color=col, zorder=3,
                    edgecolor='white', linewidth=0.8)
            if val:
                ax.text(left + val / n / 2, i, str(val), ha='center', va='center',
                        fontsize=6.8, color='white')
            left += val / n
    ax.set_yticks([0, 1])
    ax.set_yticklabels(['request', '+ invariant'], fontsize=6.5)
    ax.set_ylim(1.6, -0.6)
    ax.set_xlim(0, 1)
    ax.set_title(f'{title}   rot {rot(bP, bR):.0%} to {rot(tP, tR):.0%}',
                 fontsize=7.2, loc='left', pad=2.5, color=fs.INK)
    ax.spines[['top', 'right', 'left']].set_visible(False)
    ax.tick_params(left=False, labelsize=6.5)
    if ax is not axes[-1]:
        ax.tick_params(bottom=False)
        ax.spines['bottom'].set_visible(False)

axes[-1].set_xticks([0, .5, 1])
axes[-1].set_xticklabels(['0', '50%', '100%'], fontsize=6.5)
axes[-1].set_xlabel(
    f"pooled over {tot[chr(39)+chr(110)+chr(39)] if False else tot["n"]} model-task pairs: rot "
    f"{rot(tot['bP'], tot['bR']):.0%} to {rot(tot['tP'], tot['tR']):.0%}, "
    f"{tot['up']} improve, {tot['dn']} worsen, $p={pval:.4f}$", fontsize=6.3)
h = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (BLUE, ORANGE, GREY)]
fig.legend(h, ['efficient', 'cost gap', 'incorrect'], fontsize=6.5,
           loc='upper center', bbox_to_anchor=(0.56, 1.035), ncol=3, frameon=False)
fig.tight_layout(h_pad=0.9)
plt.savefig('paper/figs/intervention.pdf', bbox_inches='tight')
plt.savefig('/tmp/intervention.png', dpi=200, bbox_inches='tight')
print(f"wrote paper/figs/intervention.pdf ({len(rows)} arms, {tot['n']} pairs, p={pval:.4f})")
