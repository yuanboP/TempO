"""Three things the paper currently asserts only in prose, in one float.

(a) Contamination stratification. If memorising the upstream fix explained the
    result, rot would be lower on the tasks whose fix models can recite. It is
    higher, and it survives on a control set mined after every model's cutoff.
(b) Rank stability. Resampling each configuration from the measured run-to-run
    swing shows the leaderboard's middle is not an ordering.
(c) Awareness and outcome. Trajectories with a visible cost signal regress less,
    but only half have one.

Panels share a horizontal layout and the paper's colours so the float reads as
one argument -- "here is why you should believe the number" -- rather than three
unrelated charts.
"""
import json, collections
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

BLUE, ORANGE, GREY = '#1f5c99', '#f0a04b', '#b0b0b0'
fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.05))

# ---------------------------------------------------------------- (a)
per = json.load(open('data/per_task_headline.json'))
# Same three groups per_task_headline.py uses. "Clean" is neither
# closed-book-recallable nor borderline, which is five tasks, not seven --
# quoting it over all non-recallable tasks gives 42% instead of the 38% the
# paper reports.
BURNED = {'jinja-title-brackets', 'lodash-by-iteratee', 'shapely-split-endpoint',
          'sphinx-type-alias-xref', 'svelte-style-directives',
          'vue-stable-scoped-slots'}
RISKY = {'celery-gevent-terminate', 'redis-client-unblock'}
def rot(tasks):
    P = sum(per[t].get('P', 0) for t in tasks if t in per)
    R = sum(per[t].get('R', 0) for t in tasks if t in per)
    return (R / (P + R) if P + R else 0), P + R
clean_t = [t for t in per if t not in BURNED and t not in RISKY]
burn_t = [t for t in per if t in BURNED]
r_all, n_all = rot(list(per))
r_cln, n_cln = rot(clean_t)
r_brn, n_brn = rot(burn_t)
CTRL = [(0.38, 'cfg 1'), (0.44, 'cfg 2')]          # post-cutoff control set
ax = axes[0]
bars = [('all', r_all, n_all, BLUE),
        ('clean', r_cln, n_cln, BLUE),
        ('recall-\nable', r_brn, n_brn, ORANGE),
        ('post-\ncutoff', sum(c for c, _ in CTRL) / 2, None, GREY)]
for i, (lab, v, n, c) in enumerate(bars):
    ax.bar(i, v, color=c, width=.62)
    ax.text(i, v + .03, f'{v:.0%}' + (f'\nn={n}' if n else ''), ha='center',
            fontsize=5.8)
ax.set_xticks(range(len(bars)))
ax.set_xticklabels([b[0] for b in bars], fontsize=6.2)
ax.set_ylim(0, .78); ax.set_ylabel('rot rate', fontsize=7)
ax.set_title('(a) memorisation does not explain it', fontsize=7, loc='left')

# ---------------------------------------------------------------- (b)
import subprocess, re
out = subprocess.run(['python3', 'scripts/rank_intervals.py'],
                     capture_output=True, text=True).stdout
rows = []
for ln in out.splitlines():
    m = re.match(r'^(.+?)\s{2,}([\d.]+)\s+(\d+)\s+(\d+)--(\d+)\s*$', ln.strip())
    if m:
        rows.append((m.group(1).strip(), float(m.group(2)),
                     int(m.group(3)), int(m.group(4)), int(m.group(5))))
rows.sort(key=lambda r: r[2])
ax = axes[1]
for i, (lab, wss, med, lo, hi) in enumerate(rows):
    ax.plot([lo, hi], [i, i], color=GREY, lw=1.6, solid_capstyle='round')
    ax.plot([med], [i], 'o', color=BLUE, ms=2.4)
ax.set_ylim(-1, len(rows)); ax.invert_yaxis()
ax.set_yticks([]); ax.set_xlabel('rank among 21 configurations', fontsize=6.5)
ax.tick_params(labelsize=6)
ax.set_title('(b) the middle is not an ordering', fontsize=7, loc='left')

# ---------------------------------------------------------------- (c)
st = {r['trial']: r for r in json.load(open('data/stage_final.json'))}
ver = json.load(open('data/trial_verdicts.json'))
g = collections.defaultdict(collections.Counter)
for t in st:
    if t in ver:
        g['aware' if st[t]['stage'] != 'none' else 'never'][ver[t]] += 1
ax = axes[2]
for i, k in enumerate(['never', 'aware']):
    P, R = g[k]['P'], g[k]['R']
    v = R / (P + R)
    ax.bar(i, v, color=ORANGE if k == 'never' else BLUE, width=.55)
    ax.text(i, v + .03, f'{v:.0%}\nn={P+R}', ha='center', fontsize=6)
ax.set_xticks([0, 1])
ax.set_xticklabels(['no visible\ncost signal', 'signal\npresent'], fontsize=6)
ax.set_ylim(0, .78); ax.set_ylabel('rot rate', fontsize=7)
ax.set_title('(c) noticing helps, half never do', fontsize=7, loc='left')

for ax in axes:
    ax.spines[['top', 'right']].set_visible(False)
    ax.tick_params(labelsize=6)
plt.tight_layout(pad=.35, w_pad=1.6)
plt.savefig('paper/figs/validity_panel.pdf', bbox_inches='tight')
print(f'wrote paper/figs/validity_panel.pdf')
print(f'  (a) all {r_all:.0%} n={n_all} | clean {r_cln:.0%} n={n_cln} | '
      f'recallable {r_brn:.0%} n={n_brn}')
print(f'  (b) {len(rows)} configurations parsed')
print(f'  (c) never {g["never"]["R"]/(g["never"]["P"]+g["never"]["R"]):.0%} | '
      f'aware {g["aware"]["R"]/(g["aware"]["P"]+g["aware"]["R"]):.0%}')
