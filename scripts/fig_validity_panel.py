"""Two validity checks used in the paper.

(a) Contamination stratification. If memorising the upstream fix explained the
    result, rot would be concentrated on the tasks whose fix models can recite.
    It is lower there, and the gap survives in a post-February-16 temporal audit.
(b) Awareness and outcome. Trajectories with a visible cost signal regress less,
    but only half have one.
"""
import json, collections
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

BLUE, ORANGE, GREY = '#1f5c99', '#f0a04b', '#b0b0b0'
fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.05))

# ---------------------------------------------------------------- (a)
cells = json.load(open('data/canonical_cell_index.json'))
assert len(cells) == 442
per = collections.defaultdict(collections.Counter)
verdict_key = {'PASS(efficient)': 'P', 'FAIL(regressed)': 'R',
               'FAIL(correctness)': 'C'}
for cell in cells:
    per[cell['task']][verdict_key[cell['verdict']]] += 1
# "Clean" is neither closed-book-recallable nor borderline.
import sys; sys.path.insert(0, 'scripts')
from pool24_map import EXCLUDED
BURNED = {'lodash-by-iteratee', 'shapely-split-endpoint',
          'sphinx-type-alias-xref', 'svelte-style-directives',
          'vue-stable-scoped-slots'} - EXCLUDED
RISKY = {'celery-gevent-terminate', 'redis-client-unblock'}
probe_tasks = {cell['task'] for cell in cells if cell['wave'] == 1}
def rot(tasks):
    P = sum(per[t].get('P', 0) for t in tasks if t in per)
    R = sum(per[t].get('R', 0) for t in tasks if t in per)
    return (R / (P + R) if P + R else 0), P + R
clean_t = [t for t in probe_tasks if t not in BURNED and t not in RISKY]
burn_t = [t for t in probe_tasks if t in BURNED]
r_all, n_all = rot(list(per))
r_cln, n_cln = rot(clean_t)
r_brn, n_brn = rot(burn_t)
# The released index keeps every control cell; the paper reports only these
# configurations. The bar averages whatever this list selects.
CTRL_MODELS = {'GPT-5.6 Luna max'}
control = [c for c in json.load(open('data/control_cell_index.json'))
           if c['model'] in CTRL_MODELS]
ctrl_counts = collections.defaultdict(collections.Counter)
for cell in control:
    ctrl_counts[cell['model']][verdict_key[cell['verdict']]] += 1
CTRL = [(c['R'] / (c['P'] + c['R']), model)
        for model, c in sorted(ctrl_counts.items())]
ax = axes[0]
bars = [('scored\nset', r_all, n_all, BLUE),
        ('clean', r_cln, n_cln, BLUE),
        ('recall-\nable', r_brn, n_brn, ORANGE),
        ('post-\ncutoff', sum(c for c, _ in CTRL) / len(CTRL), None, GREY)]
for i, (lab, v, n, c) in enumerate(bars):
    ax.bar(i, v, color=c, width=.62)
    ax.text(i, v + .03, f'{v:.0%}' + (f'\nn={n}' if n else ''), ha='center',
            fontsize=5.8)
ax.set_xticks(range(len(bars)))
ax.set_xticklabels([b[0] for b in bars], fontsize=6.2)
ax.set_ylim(0, .78); ax.set_ylabel('rot rate', fontsize=7)
ax.set_title('(a) memorization does not explain it', fontsize=7, loc='left')
ax.tick_params(labelsize=6)

# ---------------------------------------------------------------- (b)
# the awareness frame is a regrouping of the same scored pool, so a task
# dropped from scoring must leave here too or the two disagree
st = {r['trial']: r for r in json.load(open('data/stage_final.json'))
      if r['task'] not in EXCLUDED}
ver = json.load(open('data/trial_verdicts.json'))
g = collections.defaultdict(collections.Counter)
for t in st:
    if t in ver:
        g['aware' if st[t]['stage'] != 'none' else 'never'][ver[t]] += 1
ax = axes[1]
for i, k in enumerate(['never', 'aware']):
    P, R = g[k]['P'], g[k]['R']
    v = R / (P + R)
    ax.bar(i, v, color=ORANGE if k == 'never' else BLUE, width=.55)
    ax.text(i, v + .03, f'{v:.0%}\nn={P+R}', ha='center', fontsize=6)
ax.set_xticks([0, 1])
ax.set_xticklabels(['no visible\ncost signal', 'signal\npresent'], fontsize=6)
ax.set_ylim(0, .78); ax.set_ylabel('rot rate', fontsize=7)
ax.set_title('(b) visible signal tracks lower rot', fontsize=7, loc='left')

for ax in axes:
    ax.spines[['top', 'right']].set_visible(False)
    ax.tick_params(labelsize=6)
plt.tight_layout(pad=.35, w_pad=1.6)
plt.savefig('paper/figs/validity_panel.pdf', bbox_inches='tight')
print(f'wrote paper/figs/validity_panel.pdf')
print(f'  (a) all {r_all:.0%} n={n_all} | clean {r_cln:.0%} n={n_cln} | '
      f'recallable {r_brn:.0%} n={n_brn}')
print(f'  (b) never {g["never"]["R"]/(g["never"]["P"]+g["never"]["R"]):.0%} | '
      f'aware {g["aware"]["R"]/(g["aware"]["P"]+g["aware"]["R"]):.0%}')
