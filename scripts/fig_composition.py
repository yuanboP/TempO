"""Figure 1: one stacked bar per model. The boundary between the dark and the
hatched band is exactly the gap between "scored on functional correctness" and
"scored with the unstated cost contract". Generated only from the canonical
scoreboard so it cannot drift from Table 1.
"""
import json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

SHORT = {'GPT-5.6 Sol': 'GPT-5.6 Sol', 'GPT-5.6 Terra': 'GPT-5.6 Terra',
         'GPT-5.6 Luna': 'GPT-5.6 Luna', 'Claude Fable 5': 'Claude Fable 5',
         'Claude Opus 5': 'Claude Opus 5', 'Claude Sonnet 5': 'Claude Sonnet 5',
         'Claude Opus 4.8': 'Claude Opus 4.8', 'Grok-4.5': 'Grok-4.5'}

# Grok-4.5 is reported separately in the paper (its trials predate the oracle
# audit), so it is not drawn here.
EXCLUDED = {'Grok-4.5'}
rows = [r for r in json.load(open('data/table_final_standard.json'))
        if r['model'] not in EXCLUDED]
agg = {}
for r in rows:
    a = agg.setdefault(SHORT[r['model']], [0, 0, 0])
    a[0] += r['P']; a[1] += r['R']; a[2] += r['n']
order = sorted(agg.items(), key=lambda kv: kv[1][0] / kv[1][2])

fig, ax = plt.subplots(figsize=(6.6, 3.3))
PASS, REG, INC = '#1f5c99', '#f0a04b', '#dcdcdc'
for i, (lab, (P, R, n)) in enumerate(order):
    p, r_ = P / n, R / n
    ax.barh(i, p, color=PASS, height=0.62, zorder=3)
    ax.barh(i, r_, left=p, color=REG, height=0.62, zorder=3,
            hatch='//', edgecolor='white', linewidth=0.0)
    ax.barh(i, 1 - p - r_, left=p + r_, color=INC, height=0.62, zorder=3)
    ax.text(p / 2, i, f'{p:.2f}', ha='center', va='center', fontsize=8,
            color='white', zorder=4)
    ax.text(p + r_ / 2, i, f'{r_:.2f}', ha='center', va='center', fontsize=8,
            color='#4a2d00', zorder=4)

ax.set_yticks(range(len(order)))
ax.set_yticklabels([lab for lab, _ in order], fontsize=9)
ax.set_xlim(0, 1.0); ax.set_xticks([0, .2, .4, .6, .8, 1.0])
ax.tick_params(axis='x', labelsize=8)
ax.set_xlabel('share of trials', fontsize=9)
ax.spines[['top', 'right', 'left']].set_visible(False)
ax.grid(axis='x', alpha=0.25, lw=0.6, zorder=0)
ax.legend(handles=[Patch(facecolor=PASS, label='efficient (Pass)'),
                   Patch(facecolor=REG, hatch='//', label='functionally correct but regressed'),
                   Patch(facecolor=INC, label='functionally incorrect')],
          fontsize=8, frameon=False, ncol=3,
          loc='upper center', bbox_to_anchor=(0.5, -0.20))
plt.tight_layout()
plt.savefig('paper/figs/composition.pdf', bbox_inches='tight')
print('ok')
