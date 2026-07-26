"""The instruction ladder as a figure: two waves per rung, noise floor shaded."""
import json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

d = json.load(open('data/o1_wave_verdicts.json'))
def p(j): return sum(1 for v in d[j].values() if v and v.startswith('PASS'))
ARMS = [('no suffix (baseline)', ['terra-med-clean19', 'terramed-clean']),
        ('process rule', ['terra-med-h2', 'terra-med-h2-k2']),
        ('generic quality advice', ['terra-med-h1', 'terra-med-h1-k2']),
        ('reuse admonition', ['terra-med-hreuse-k2']),
        ('cost-envelope self-oracle', ['terra-med-h3', 'terra-med-h3-k2'])]

fig, ax = plt.subplots(figsize=(6.0, 2.5))
base = (p(ARMS[0][1][0]) + p(ARMS[0][1][1])) / 2
for i, (lab, jobs) in enumerate(ARMS):
    vals = [p(j) for j in jobs]
    top = lab.startswith('cost')
    col = '#1f5c99' if top else '#9dbdd8'
    ax.scatter(vals, [i] * len(vals), s=52, color=col, zorder=3,
               edgecolors='white', linewidths=1.0)
    if len(vals) > 1:
        ax.plot([min(vals), max(vals)], [i, i], color=col, lw=2.2, zorder=2)
    m = sum(vals) / len(vals)
    ax.text(max(vals) + 0.45, i, f'{m:.1f}/13', va='center', fontsize=8,
            color='#333333', fontweight='bold' if top else 'normal')

ax.axvspan(base, base + 3, color='#f0f0f0', zorder=0)
ax.text(base + 1.5, len(ARMS) - 0.35, 'run-to-run noise floor', ha='center',
        fontsize=7, color='#777777', style='italic')
ax.set_yticks(range(len(ARMS)))
ax.set_yticklabels([a[0] for a in ARMS], fontsize=8.5)
ax.set_xlim(0, 14); ax.set_xticks(range(0, 14, 2))
ax.tick_params(axis='x', labelsize=8)
ax.set_xlabel('tasks passed (of 13), one point per wave', fontsize=8.5)
ax.spines[['top', 'right', 'left']].set_visible(False)
ax.grid(axis='x', alpha=0.2, lw=0.6, zorder=0)
plt.tight_layout()
plt.savefig('paper/figs/ladder.pdf', bbox_inches='tight')
print('ok')
