"""Hero figure: the same decomposition by model and by task, side by side.

These were two floats. They are one argument -- every model's bar looks like
every other's, and the task bars run from all-clean to all-rotted -- so the
contrast belongs inside a single frame where the eye can make it directly,
rather than across a page break. Shared colours, shared x axis.
"""
import json, collections
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

PASS, REG, INC = '#1f5c99', '#f0a04b', '#dcdcdc'
SHORT = {'GPT-5.6 Sol': 'GPT-5.6 Sol', 'GPT-5.6 Terra': 'GPT-5.6 Terra',
         'GPT-5.6 Luna': 'GPT-5.6 Luna', 'Claude Fable 5': 'Claude Fable 5',
         'Claude Opus 5': 'Claude Opus 5', 'Claude Sonnet 5': 'Claude Sonnet 5',
         'Claude Opus 4.8': 'Claude Opus 4.8'}

rows = [r for r in json.load(open('data/table_final_standard.json'))
        if r['model'] != 'Grok-4.5']
agg = {}
for r in rows:
    a = agg.setdefault(SHORT[r['model']], [0, 0, 0])
    a[0] += r['P']; a[1] += r['R']; a[2] += r['n']
bymodel = sorted(agg.items(), key=lambda kv: kv[1][0] / kv[1][2])

per = json.load(open('data/per_task_headline.json'))
bytask = []
for t, c in per.items():
    P, R, C = c.get('P', 0), c.get('R', 0), c.get('C', 0)
    n = P + R + C
    if n:
        bytask.append((t, P, R, C, n, R / (P + R) if P + R else 0))
bytask.sort(key=lambda r: r[5])

fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.45),
                         gridspec_kw={'width_ratios': [1, 1.05]})

ax = axes[0]
for i, (lab, (P, R, n)) in enumerate(bymodel):
    p, r_ = P / n, R / n
    ax.barh(i, p, color=PASS, height=.66, zorder=3)
    ax.barh(i, r_, left=p, color=REG, height=.66, zorder=3,
            hatch='//', edgecolor='white', linewidth=0)
    ax.barh(i, 1 - p - r_, left=p + r_, color=INC, height=.66, zorder=3)
    ax.text(p / 2, i, f'{p:.2f}', ha='center', va='center', fontsize=6,
            color='white', zorder=4)
ax.set_yticks(range(len(bymodel)))
ax.set_yticklabels([l for l, _ in bymodel], fontsize=6.4)
ax.set_title('(a) by model', fontsize=7.5, loc='left')

ax = axes[1]
for i, (t, P, R, C, n, rot) in enumerate(bytask):
    p, r_, c_ = P / n, R / n, C / n
    ax.barh(i, p, color=PASS, height=.66, zorder=3)
    ax.barh(i, r_, left=p, color=REG, height=.66, zorder=3,
            hatch='//', edgecolor='white', linewidth=0)
    ax.barh(i, c_, left=p + r_, color=INC, height=.66, zorder=3)
    ax.text(1.10, i, f'{rot:.0%}', va='center', ha='right', fontsize=5.6,
            color='#333')
    ax.text(1.19, i, f'{P+R}', va='center', ha='right', fontsize=5.2,
            color='#888')
ax.text(1.10, len(bytask) - .1, 'rot', ha='right', fontsize=5.6,
        color='#333', fontweight='bold')
ax.text(1.20, len(bytask) - .1, 'corr.', ha='right', fontsize=5.2, color='#888')
ax.set_yticks(range(len(bytask)))
ax.set_yticklabels([t for t, *_ in bytask], fontsize=5.6)
ax.set_title('(b) by task', fontsize=7.5, loc='left')

for ax in axes:
    ax.set_xlim(0, 1.0); ax.set_xticks([0, .5, 1.0])
    ax.set_xticklabels(['0', '.5', '1'], fontsize=6)
    ax.set_xlabel('share of trials', fontsize=6.8)
    ax.spines[['top', 'right', 'left']].set_visible(False)
    ax.tick_params(axis='y', length=0)
axes[1].set_xlim(0, 1.0)

fig.legend(handles=[Patch(facecolor=PASS, label='Pass (efficient)'),
                    Patch(facecolor=REG, hatch='//', label='Fail (regressed)'),
                    Patch(facecolor=INC, label='Fail (correctness)')],
           loc='lower center', ncol=3, frameon=False, fontsize=6.6,
           bbox_to_anchor=(.5, -.10))
plt.tight_layout(pad=.3, w_pad=2.0)
plt.savefig('paper/figs/composition_pair.pdf', bbox_inches='tight')
print('wrote paper/figs/composition_pair.pdf '
      f'({len(bymodel)} models, {len(bytask)} tasks)')
