"""Per-cell verdict grid: every headline task against every model-tier.

The aggregate figures show that models look alike and tasks do not; this shows
the cells those aggregates are made of, so a reader can see which task each
configuration lost and check that the pattern is columns-alike/rows-different
rather than noise.

Verdicts are categorical, not scores, so the grid is drawn in the paper's own
three colours rather than a continuous ramp: solving a task efficiently, solving
it and regressing, and not solving it are different kinds of outcome, and a
gradient would imply an ordering between the latter two that we do not claim.

Self-check: the per-cell grid is re-aggregated to model-tier P/R/C and compared
against data/table_final_standard.json. Any mismatch is printed and the figure
is still written, because the mismatch is itself the thing worth seeing.
"""
import json, glob, os, collections, re
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

ns = {}
exec(open('scripts/per_task_headline.py').read().split('per = collections')[0], ns)
SCORING, TIER13 = ns['SCORING'], ns['TIER13']
rv, repaired, EPOCH, UNMODIFIED = ns['rv'], ns['repaired'], ns['EPOCH'], ns['UNMODIFIED']

# job name -> (model, tier). Two jobs can be the same configuration run twice;
# those are merged by pass@any, exactly as Table 1 does.
MODEL = [('sol', 'GPT-5.6 Sol'), ('terra', 'GPT-5.6 Terra'), ('luna', 'GPT-5.6 Luna'),
         ('fable5', 'Claude Fable 5'), ('opus5', 'Claude Opus 5'),
         ('opus48', 'Claude Opus 4.8'), ('sonnet5', 'Claude Sonnet 5')]
# tier tokens as they appear in job names, normalised to the canonical
# scoreboard's spelling so the two can be compared cell by cell
TIER = [('ultra', 'ultra'), ('xhigh', 'xhigh'), ('max', 'max'),
        ('med', 'medium'), ('high', 'high')]
ORDER = ['medium', 'high', 'xhigh', 'ultra', 'max']
SHOW = {'medium': 'Med', 'high': 'High', 'xhigh': 'xHigh',
        'ultra': 'Ultra', 'max': 'Max'}


def config(job):
    j = job.lower()
    m = next((v for k, v in MODEL if j.startswith(k)), None)
    t = next((v for k, v in TIER if k in j), None)
    return (m, t) if m and t else None


rank = {'C': 0, 'R': 1, 'P': 2}
grid = collections.defaultdict(dict)          # (model,tier) -> task -> code
for job in SCORING:
    cfg = config(job)
    if not cfg:
        print(f'  !! unmapped job {job}')
        continue
    for td in glob.glob(f'jobs/{job}/perfprep-*__*'):
        stem = os.path.basename(td).split('__')[0].replace('perfprep-', '')
        task = next((t for t in TIER13 if stem.startswith(t[:26])), None)
        if not task:
            continue
        v = repaired.get(td)
        if v is None:
            vp = td + '/verifier/test-stdout.txt'
            if task in UNMODIFIED or (os.path.exists(vp)
                                      and os.path.getmtime(vp) > EPOCH):
                v = rv(td)
        if not v:
            continue
        code = 'P' if v.startswith('PASS') else ('R' if 'regress' in v else 'C')
        prev = grid[cfg].get(task)
        if prev is None or rank[code] > rank[prev]:
            grid[cfg][task] = code

# --- self-check against the canonical scoreboard -------------------------
canon = {(r['model'], r['tier']): r
         for r in json.load(open('data/table_final_standard.json'))}
mismatch = 0
for cfg, cells in sorted(grid.items()):
    c = collections.Counter(cells.values())
    ref = canon.get(cfg)
    if not ref:
        continue
    if (c['P'], c['R'], c['C']) != (ref['P'], ref['R'], ref['C']):
        mismatch += 1
        print(f'  mismatch {cfg}: grid P{c["P"]}/R{c["R"]}/C{c["C"]} '
              f'vs table P{ref["P"]}/R{ref["R"]}/C{ref["C"]}')
print(f'cells: {sum(len(v) for v in grid.values())} over {len(grid)} configurations; '
      f'{mismatch} configuration(s) disagree with table_final_standard.json')

# --- draw ----------------------------------------------------------------
cols = sorted(grid, key=lambda k: (k[0], ORDER.index(k[1]) if k[1] in ORDER else 9))
tasks = sorted(TIER13, key=lambda t: -sum(
    1 for c in cols if grid[c].get(t) == 'R'))
COL = {'P': '#1f5c99', 'R': '#f0a04b', 'C': '#dcdcdc'}

fig, ax = plt.subplots(figsize=(7.0, 3.4))
for xi, c in enumerate(cols):
    for yi, t in enumerate(tasks):
        code = grid[c].get(t)
        if code is None:
            continue
        ax.add_patch(plt.Rectangle((xi, yi), .92, .92, facecolor=COL[code],
                                   edgecolor='white', linewidth=.6,
                                   hatch='///' if code == 'R' else None))
ax.set_xlim(-.1, len(cols)); ax.set_ylim(-.1, len(tasks))
ax.set_xticks([i + .46 for i in range(len(cols))])
ax.set_xticklabels([f'{m.replace("GPT-5.6 ","").replace("Claude ","")} {SHOW[t]}'
                    for m, t in cols], rotation=45, ha='left', fontsize=6)
ax.xaxis.set_ticks_position('top')
ax.set_yticks([i + .46 for i in range(len(tasks))])
ax.set_yticklabels(tasks, fontsize=6)
ax.tick_params(length=0)
ax.invert_yaxis()
for s in ax.spines.values():
    s.set_visible(False)
ax.legend(handles=[Patch(facecolor=COL['P'], label='Pass (efficient)'),
                   Patch(facecolor=COL['R'], hatch='///', label='Fail (regressed)'),
                   Patch(facecolor=COL['C'], label='Fail (correctness)'),
                   Patch(facecolor='white', label='not run')],
          loc='upper center', bbox_to_anchor=(.5, -.04), ncol=4,
          frameon=False, fontsize=6.5)
plt.tight_layout(pad=.2)
plt.savefig('paper/figs/cellgrid.pdf', bbox_inches='tight')
print('wrote paper/figs/cellgrid.pdf')
