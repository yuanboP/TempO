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
         'Kimi-K3': 'Kimi-K3',
         'Grok-4.5': 'Grok-4.5'}
# Long replication task names get a display-only short form; the released
# records keep the full name.
TSHORT = {'openmetadata-openlineage-symlink-resolution': 'openmetadata-symlink',
          'cli-project-item-field-columns': 'cli-project-columns',
          'cpp-httplib-static-validators': 'cpp-httplib-validators',
          'ecto-many-to-many-join-conflict': 'ecto-m2m-join',
          'aiohttp-parser-middleware': 'aiohttp-middleware'}

rows = json.load(open('data/table_merged_standard.json'))
agg = {}
for r in rows:
    a = agg.setdefault(SHORT[r['model']], [0, 0, 0])
    a[0] += r['P']; a[1] += r['R']; a[2] += r['n']
bymodel = sorted(agg.items(), key=lambda kv: kv[1][0] / kv[1][2])

# Pooling over tiers hides a paired effect: 14 of 16 verified
# higher-vs-medium comparisons cut rot. Overlay each verified model's tier range on the efficient
# segment so the pooled bar cannot be read as the whole story. Full-coverage
# cells only, so the range is not a coverage artefact.
# Kimi-K3 used to be excluded here, from when its tiers were not yet verified.
# All three now run at full coverage, and this rule is a descriptive
# efficient-pass range, not the paired rot test Kimi is held out of, so there
# is nothing to exclude it from. Leaving it out made it the only bar without a
# rule, which reads as a rendering fault rather than a decision.
tierspan = {}
for r in rows:
    if r['n'] >= 17:
        tierspan.setdefault(SHORT[r['model']], []).append(r['P'] / r['n'])
tierspan = {k: (min(v), max(v)) for k, v in tierspan.items() if len(v) > 1}

per = collections.defaultdict(collections.Counter)
cells = json.load(open('data/canonical_cell_index.json'))
assert len(cells) == 442
verdict_key = {'PASS(efficient)': 'P', 'FAIL(regressed)': 'R',
               'FAIL(correctness)': 'C'}
for cell in cells:
    per[cell['task']][verdict_key[cell['verdict']]] += 1
bytask = []
for t, c in per.items():
    P, R, C = c.get('P', 0), c.get('R', 0), c.get('C', 0)
    n = P + R + C
    if n:
        bytask.append((TSHORT.get(t, t), P, R, C, n, R / (P + R) if P + R else 0))
bytask.sort(key=lambda r: r[5])

fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.9),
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
    span = tierspan.get(lab)
    if span:
        lo, hi = span
        ax.plot([lo, hi], [i - .42, i - .42], color='#12385f', lw=1.0,
                solid_capstyle='butt', zorder=5)
        for x in span:
            ax.plot([x, x], [i - .50, i - .34], color='#12385f', lw=1.0, zorder=5)
ax.set_yticks(range(len(bymodel)))
ax.set_yticklabels([l for l, _ in bymodel], fontsize=6.4)
ax.set_title('(a) by model, with verified-effort range', fontsize=7.5, loc='left')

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
ax.set_yticklabels([t for t, *_ in bytask], fontsize=5.0)
ax.set_title('(b) by task', fontsize=7.5, loc='left')

for ax in axes:
    ax.set_xlim(0, 1.0); ax.set_xticks([0, .5, 1.0])
    ax.set_xticklabels(['0', '.5', '1'], fontsize=6)
    ax.set_xlabel('share of trials', fontsize=6.8)
    ax.spines[['top', 'right', 'left']].set_visible(False)
    ax.tick_params(axis='y', length=0)
axes[1].set_xlim(0, 1.0)

fig.legend(handles=[Patch(facecolor=PASS, label='Pass (efficient)'),
                    Patch(facecolor=REG, hatch='//', label='Fail (cost-gap)'),
                    Patch(facecolor=INC, label='Fail (correctness)')],
           loc='lower center', ncol=3, frameon=False, fontsize=6.6,
           bbox_to_anchor=(.5, -.10))
plt.tight_layout(pad=.3, w_pad=2.0)
plt.savefig('paper/figs/composition_pair.pdf', bbox_inches='tight')
print('wrote paper/figs/composition_pair.pdf '
      f'({len(bymodel)} models, {len(bytask)} tasks)')
