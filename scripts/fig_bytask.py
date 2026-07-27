"""Companion to Figure 1: the same decomposition, by task instead of by model.

Deliberately the same visual grammar (same colours, same hatching, same stacking
order) so the two read as a pair. That pairing is the finding: every model's bar
looks roughly the same, while the task bars run from all-clean to all-rotted.
Rot is universal across models and structured across tasks.

Sorted by rot rate among correct solutions, which is the quantity the paper
reports; the bars themselves are shares of all trials, as in Figure 1.
"""
import json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

PASS, REG, INC = '#1f5c99', '#f0a04b', '#dcdcdc'

per = json.load(open('data/per_task_headline.json'))
rows = []
for t, c in per.items():
    P, R, C = c.get('P', 0), c.get('R', 0), c.get('C', 0)
    n = P + R + C
    if not n:
        continue
    rot = R / (P + R) if P + R else 0.0
    rows.append((t, P, R, C, n, rot))
rows.sort(key=lambda r: r[5])

fig, ax = plt.subplots(figsize=(3.35, 2.15))
for i, (t, P, R, C, n, rot) in enumerate(rows):
    p, r_, c_ = P / n, R / n, C / n
    ax.barh(i, p, color=PASS, height=0.66, zorder=3)
    ax.barh(i, r_, left=p, color=REG, height=0.66, zorder=3,
            hatch='//', edgecolor='white', linewidth=0.0)
    ax.barh(i, c_, left=p + r_, color=INC, height=0.66, zorder=3)
    # the denominator matters: a task with two correct solutions can show
    # 100% rot without saying much, and the grey band already hints at it
    ax.text(1.11, i, f'{rot:.0%}', va='center', ha='right', fontsize=5.8,
            color='#333333')
    ax.text(1.20, i, f'{P + R}', va='center', ha='right', fontsize=5.4,
            color='#888888')

ax.set_yticks(range(len(rows)))
ax.set_yticklabels([t for t, *_ in rows], fontsize=5.8)
ax.set_xlim(0, 1.0)
ax.set_xticks([0, .5, 1.0])
ax.set_xticklabels(['0', '.5', '1'], fontsize=6)
ax.set_xlabel('share of trials', fontsize=6.8)
ax.text(1.10, len(rows) - 0.1, 'rot', ha='right', fontsize=5.8,
        color='#333333', fontweight='bold')
ax.text(1.215, len(rows) - 0.1, 'corr.', ha='right', fontsize=5.4,
        color='#888888')
ax.spines[['top', 'right', 'left']].set_visible(False)
ax.tick_params(axis='y', length=0)
plt.tight_layout(pad=.2)
plt.savefig('paper/figs/bytask.pdf', bbox_inches='tight')
print('wrote paper/figs/bytask.pdf')
for t, P, R, C, n, rot in rows:
    print(f'  {t:28} P={P:3} R={R:3} C={C:3}  rot={rot:.0%}')
