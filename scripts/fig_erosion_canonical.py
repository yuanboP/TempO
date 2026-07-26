"""Pass-rate vs rot-rate figure, generated ONLY from data/table_final_standard.json
so it cannot drift from Table 1. Anonymized labels A1..C1 as in the paper.
"""
import json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

LABEL = {'GPT-5.6 Sol': 'GPT-5.6 Sol', 'GPT-5.6 Terra': 'GPT-5.6 Terra',
         'GPT-5.6 Luna': 'GPT-5.6 Luna', 'Claude Fable 5': 'Fable 5',
         'Claude Opus 5': 'Opus 5', 'Claude Sonnet 5': 'Sonnet 5',
         'Claude Opus 4.8': 'Opus 4.8', 'Grok-4.5': 'Grok-4.5'}
COLOR = {'GPT-5.6 Sol': '#0072B2', 'GPT-5.6 Terra': '#009E73',
         'GPT-5.6 Luna': '#56B4E9', 'Fable 5': '#D55E00', 'Opus 5': '#E69F00',
         'Sonnet 5': '#CC79A7', 'Opus 4.8': '#8C564B', 'Grok-4.5': '#666666'}
ORDER = ['low', 'default', 'medium', 'high', 'xhigh', 'ultra', 'max']
SHORT = {'medium': 'med', 'high': 'high', 'xhigh': 'xhi', 'ultra': 'ult',
         'max': 'max', 'default': 'def', 'low': 'low'}

rows = json.load(open('data/table_final_standard.json'))
by = {}
for r in rows:
    by.setdefault(LABEL[r['model']], []).append(r)

fig, ax = plt.subplots(figsize=(5.4, 4.0))
for lab, rs in sorted(by.items()):
    rs = [r for r in rs if r['P'] + r['R'] >= 6]           # need enough correct solutions
    rs.sort(key=lambda r: ORDER.index(r['tier']))
    xs = [r['P'] / r['n'] for r in rs]
    ys = [r['R'] / (r['P'] + r['R']) for r in rs]
    c = COLOR[lab]
    if len(xs) > 1:
        ax.plot(xs, ys, '-', color=c, lw=1.3, alpha=0.55, zorder=2)
    ax.scatter(xs, ys, color=c, s=46, zorder=3, edgecolors='white', linewidths=0.8)
    for x, y, r in zip(xs, ys, rs):
        ax.annotate(SHORT[r['tier']], (x, y), fontsize=6.2, color=c,
                    xytext=(0, -9), textcoords='offset points', ha='center')
    if xs:
        k = xs.index(max(xs))
        ax.annotate(lab, (xs[k], ys[k]), fontsize=8.5, color=c, fontweight='bold',
                    xytext=(7, 5), textcoords='offset points')

ax.axhspan(0, 0.20, color='#eef7ee', zorder=0)
ax.annotate('no model-tier reaches this band', (0.015, 0.10), fontsize=7,
            color='#4a7a4a', va='center')
ax.set_xlabel('pass rate (efficient solutions / all trials)', fontsize=9)
ax.set_ylabel('rot rate (regressed / functionally correct)', fontsize=9)
ax.set_xlim(0, 0.72); ax.set_ylim(0, 1.0)
ax.tick_params(labelsize=8)
ax.spines[['top', 'right']].set_visible(False)
ax.grid(alpha=0.18, lw=0.6)
plt.tight_layout()
plt.savefig('paper/figs/erosion_canonical.pdf', bbox_inches='tight')
print('wrote paper/figs/erosion_canonical.pdf')
