"""Figure: when in a trajectory does cost-awareness first appear, if ever.

Stage framing follows SlopCodeBench's checkpointed panels, but the checkpoints
are the agent's own actions rather than externally imposed rounds: plan is
everything before the first file write, early/mid/late are thirds of the
editing span, final is after the last write.

Single column, two stacked panels:
  (a) where first awareness lands, over every coded trajectory
  (b) rot rate conditional on that stage, over the subset that also carries a
      repaired-epoch verdict -- the question of whether noticing helps.
Every bar is labelled with its n, and a cell too thin to read is greyed rather
than dressed up as an estimate.
"""
import json, collections, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

STAGES = ['plan', 'early', 'mid', 'late', 'final']
LAB = {'plan': 'plan\n(before\nfirst write)', 'early': 'early', 'mid': 'mid',
       'late': 'late', 'final': 'final\n(after\nlast write)'}
BLUE, GREY, ORANGE = '#1f77b4', '#c7c7c7', '#ed9b40'
MIN_CELL = 8          # below this, a conditional rate is not worth reading

rows = json.load(open('data/stage_final.json'))
ver = json.load(open('data/trial_verdicts.json')) if os.path.exists(
    'data/trial_verdicts.json') else {}

n = len(rows)
cnt = collections.Counter(r['stage'] for r in rows)
aware = n - cnt['none']

fig, axes = plt.subplots(2, 1, figsize=(3.35, 2.9),
                         gridspec_kw={'height_ratios': [1.15, 1]})
ax = axes[0]
vals = [cnt[s] for s in STAGES]
ax.bar(range(len(STAGES)), vals, color=BLUE, width=.68)
ax.set_xticks(range(len(STAGES)))
ax.set_xticklabels([LAB[s] for s in STAGES], fontsize=6.2)
ax.set_ylabel('trajectories', fontsize=7)
ax.tick_params(labelsize=6.5)
top = max(vals) if vals else 1
for i, v in enumerate(vals):
    if v:
        ax.text(i, v + top * .03, str(v), ha='center', fontsize=6.5)
ax.set_ylim(0, top * 1.32)
ax.text(.98, .93, f'never: {cnt["none"]} of {n}', transform=ax.transAxes,
        ha='right', va='top', fontsize=6.8, color='#555')
ax.set_title(f'(a) first visible cost-awareness  (n={n})',
             fontsize=7.4, loc='left')
for s in ('top', 'right'):
    ax.spines[s].set_visible(False)

ax = axes[1]
both = [r for r in rows if r['trial'] in ver]
groups, order = {}, []
for key, sel in (('never', lambda r: r['stage'] == 'none'),
                 ('at plan', lambda r: r['stage'] == 'plan'),
                 ('while writing',
                  lambda r: r['stage'] in ('early', 'mid', 'late', 'final'))):
    P = sum(1 for r in both if sel(r) and ver[r['trial']] == 'P')
    R = sum(1 for r in both if sel(r) and ver[r['trial']] == 'R')
    if P + R:
        groups[key] = (R / (P + R), P + R)
        order.append(key)

if order:
    xs = list(range(len(order)))
    rates = [groups[k][0] for k in order]
    ns = [groups[k][1] for k in order]
    cols = [ORANGE if ns[i] >= MIN_CELL else GREY for i in xs]
    ax.bar(xs, rates, color=cols, width=.6)
    for i in xs:
        ax.text(i, rates[i] + .04, f'{rates[i]:.0%}\nn={ns[i]}',
                ha='center', fontsize=6.4)
    ax.set_xticks(xs)
    ax.set_xticklabels(order, fontsize=6.8)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel('rot rate', fontsize=7)
    ax.tick_params(labelsize=6.5)
    ax.set_title('(b) does noticing prevent the regression?',
                 fontsize=7.4, loc='left')
    if any(x < MIN_CELL for x in ns):
        ax.text(.98, .06, 'grey: n too small to read', transform=ax.transAxes,
                ha='right', fontsize=6, color='#777')
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)

plt.tight_layout(pad=.4)
os.makedirs('paper/figs', exist_ok=True)
plt.savefig('paper/figs/stage.pdf', bbox_inches='tight')
after = sum(cnt[s] for s in STAGES[1:])
print(f'wrote paper/figs/stage.pdf   n={n}, aware={aware} ({aware/n:.0%}), '
      f'plan={cnt["plan"]} ({cnt["plan"]/max(1,aware):.0%} of aware), '
      f'first noticed after writing began={after}')
print('panel (b):', {k: (f'{v[0]:.0%}', v[1]) for k, v in groups.items()})
