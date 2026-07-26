"""Figure 1: the measurement gap. Left = what functional-correctness benchmarks
score (any working solution counts). Right = what survives an efficiency check.
Generated only from data/table_final_standard.json.
"""
import json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

LABEL = {'GPT-5.6 Sol': 'A1', 'GPT-5.6 Terra': 'A2', 'GPT-5.6 Luna': 'A3',
         'Claude Fable 5': 'B1', 'Claude Opus 5': 'B2', 'Claude Sonnet 5': 'B3',
         'Claude Opus 4.8': 'B4', 'Grok-4.5': 'C1'}
PROV = {'A': '#0072B2', 'B': '#D55E00', 'C': '#666666'}

rows = json.load(open('data/table_final_standard.json'))
agg = {}
for r in rows:
    a = agg.setdefault(LABEL[r['model']], [0, 0, 0])
    a[0] += r['P']; a[1] += r['R']; a[2] += r['n']

fig, ax = plt.subplots(figsize=(6.0, 4.0))
pts = {lab: ((P + R) / n, P / n) for lab, (P, R, n) in agg.items()}

def spread(vals, gap=0.036):
    "push labels apart vertically, preserving order"
    order = sorted(vals.items(), key=lambda kv: kv[1])
    placed = {}
    last = -9.0
    for k, v in order:
        y = max(v, last + gap); placed[k] = y; last = y
    return placed

Lf = spread({k: v[0] for k, v in pts.items()})
Le = spread({k: v[1] for k, v in pts.items()})
for lab, (func, eff) in sorted(pts.items()):
    c = PROV[lab[0]]
    ax.plot([0, 1], [func, eff], '-', color=c, lw=1.8, alpha=0.85, zorder=2)
    ax.scatter([0, 1], [func, eff], color=c, s=34, zorder=3,
               edgecolors='white', linewidths=0.8)
    ax.annotate(f'{lab} {func:.2f}', (0, Lf[lab]), fontsize=8, color=c,
                xytext=(-9, 0), textcoords='offset points', ha='right', va='center')
    ax.annotate(f'{eff:.2f} {lab}', (1, Le[lab]), fontsize=8, color=c,
                xytext=(9, 0), textcoords='offset points', ha='left', va='center')

ax.set_xlim(-0.42, 1.42); ax.set_ylim(0.02, 1.12)
ax.set_xticks([0, 1])
ax.set_xticklabels(['scored on functional\ncorrectness alone',
                    'scored on functional correctness\n+ the unstated cost contract'],
                   fontsize=8.5)
ax.set_ylabel('share of trials counted as a success', fontsize=9)
ax.tick_params(axis='y', labelsize=8)
ax.spines[['top', 'right']].set_visible(False)
ax.grid(axis='y', alpha=0.18, lw=0.6)
ax.text(0.5, 0.075, 'every point of this drop is functionally correct code',
        fontsize=8.5, color='#444444', ha='center', style='italic')
plt.tight_layout()
plt.savefig('paper/figs/divergence.pdf', bbox_inches='tight')
print('ok')
