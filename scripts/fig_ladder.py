"""Naming the invariant: verdict composition per model, request alone vs augmented.

Stacked composition rather than a pass-count plot, because the trade is the
point: cost gaps collapse and a smaller number of functional failures appears
in their place. One subplot per model -- a single axis with paired rows put the
model name in the same space as the row labels and they collided.
"""
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

sys.path.insert(0, 'scripts')
import pool24_map as P
from ablation_localized import ARMS, baseline, treated

BLUE, ORANGE, GREY = '#3a6ea5', '#f0a04b', '#d0d0d0'
tasks, _, _ = P.tasks()
base = baseline(tasks)

groups = []
for model, tier, job in ARMS:
    b, t = base[(model, tier)], treated(job, tasks)
    pair = [x for x in tasks if x in b and x in t]
    bars = []
    for lab, d in (('request alone', b), ('\\ + invariant', t)):
        c = lambda k: sum(1 for x in pair if d[x] == k)
        bars.append((lab.replace('\\ ', ''), c('P'), c('R'), c('C')))
    groups.append((f'{model} / {tier}', bars, len(pair)))

fig, axes = plt.subplots(len(groups), 1, figsize=(3.35, 2.35), sharex=True)
for ax, (title, bars, n) in zip(axes, groups):
    for i, (lab, p, r, c) in enumerate(bars):
        left = 0
        for val, col in ((p, BLUE), (r, ORANGE), (c, GREY)):
            ax.barh(i, val / n, left=left, height=0.62, color=col, zorder=3)
            left += val / n
        # count inside the efficient segment; it is always wide enough here
        ax.text(p / n / 2, i, str(p), ha='center', va='center',
                fontsize=7, color='white', weight='bold')
    ax.set_yticks(range(len(bars)))
    ax.set_yticklabels([b[0] for b in bars], fontsize=7)
    ax.set_ylim(len(bars) - 0.5, -0.5)
    ax.set_xlim(0, 1)
    ax.set_title(title, fontsize=7.5, loc='left', pad=3, weight='bold')
    ax.spines[['top', 'right', 'left']].set_visible(False)
    ax.tick_params(left=False, labelsize=7)
    if ax is not axes[-1]:            # sharex keeps the ticks; only the labels go
        ax.tick_params(bottom=False)
        ax.spines['bottom'].set_visible(False)

axes[-1].set_xticks([0, .5, 1])
axes[-1].set_xticklabels(['0', '50%', '100%'], fontsize=7)
axes[-1].set_xlabel(f'share of the {groups[0][2]} tasks', fontsize=7.5)
handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (BLUE, ORANGE, GREY)]
fig.legend(handles, ['efficient', 'cost gap', 'incorrect'], fontsize=7,
           loc='upper center', bbox_to_anchor=(0.55, 1.06), ncol=3, frameon=False)
fig.tight_layout(h_pad=1.2)
plt.savefig('paper/figs/ladder.pdf', bbox_inches='tight')
plt.savefig('/tmp/ladder.png', dpi=200, bbox_inches='tight')
print(f'wrote paper/figs/ladder.pdf ({len(groups)} models, {groups[0][2]} tasks)')
