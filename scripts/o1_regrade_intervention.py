"""O1: recompute intervention ladder under repaired (new-epoch) oracles.
New verdicts from regrade-batch3 > regrade-batch2 (batch1 invalid: wrong repo dirs).
Old verdicts read from each original trial's own verifier stdout (old-epoch oracle).
Output: data/o1_intervention_regrade.json + console table.
"""
import json, glob, os, re, collections

ARMS = {  # job dir -> arm label
    'terra-med-clean19': 'baseline', 'terramed-clean': 'baseline', 'fill-terra-med': 'baseline',
    'terra-med-rerun': 'baseline',
    'terra-med-h1': 'H1', 'terra-med-h1-k2': 'H1',
    'terra-med-h2': 'H2', 'terra-med-h2-k2': 'H2',
    'terra-med-h3': 'H3', 'terra-med-h3-k2': 'H3',
    'terra-med-hreuse-k2': 'Hreuse', 'terra-med-hinted': 'Hinted',
    'sol-med-h10x': 'sol-h10x', 'luna-med-h3': 'luna-H3',
}

def read_verdict(trial_dir):
    p = trial_dir + '/verifier/test-stdout.txt'
    if not os.path.exists(p):
        return None
    txt = open(p, errors='replace').read()
    m = re.findall(r'"verdict":\s*"([^"]+)"', txt)
    return m[-1] if m else None

# 1. new-epoch verdict per micro-task (batch3 wins over batch2)
new_v = {}
for jd in ['regrade-batch2', 'regrade-batch3']:
    for td in glob.glob(f'jobs/{jd}/perfprep-rg-*__*'):
        name = os.path.basename(td).split('__')[0]
        v = read_verdict(td)
        if v:
            new_v[name] = v

# 2. micro-task -> original trial
mapping = json.load(open('data/_regrade_batch_map.json'))
rows = []
for micro, orig in mapping.items():
    if micro.startswith('TOOBIG'):
        continue
    if micro.startswith('NOCHANGE'):
        _, task, td = micro.split('::')
        job = td.split('/')[1]
        if job in ARMS:
            rows.append((ARMS[job], task, td, read_verdict(td), 'FAIL(correctness)', 'nochange'))
        continue
    job = orig.split('/')[1]
    if job not in ARMS:
        continue
    task = re.sub(r'^perfprep-', '', os.path.basename(orig).split('__')[0])
    task = re.sub(r'-h[123i][a-z]*$|-hi$', '', task)  # strip -h1/-h2/-h3/-hi suffix
    nv = new_v.get(micro)
    rows.append((ARMS[job], task, orig, read_verdict(orig), nv, 'regraded' if nv else 'no-new-verdict'))

# 3. per-arm ladder, only on tasks with new verdicts in BOTH baseline and that arm
by_arm = collections.defaultdict(list)
for arm, task, td, old, new, src in rows:
    by_arm[arm].append((task, old, new, src, td))

out = {'rows': [list(r) for r in rows], 'arms': {}}
print(f"{'arm':10} {'n':>3} {'old P/R/C':>12} {'new P/R/C':>12} {'oldWSS':>7} {'newWSS':>7}")
def wss(vs):
    n = len(vs)
    if not n: return None
    p = sum(1 for v in vs if v and v.startswith('PASS'))
    r = sum(1 for v in vs if v and 'regress' in v)
    return round((p + 0.5 * r) / n, 3)
def prc(vs):
    p = sum(1 for v in vs if v and v.startswith('PASS'))
    r = sum(1 for v in vs if v and 'regress' in v)
    c = sum(1 for v in vs if v and 'correct' in v)
    o = len(vs) - p - r - c
    return f'{p}/{r}/{c}' + (f'+{o}?' if o else '')
for arm in ['baseline', 'H1', 'H2', 'H3', 'Hreuse', 'Hinted', 'sol-h10x', 'luna-H3']:
    rs = [r for r in by_arm.get(arm, []) if r[2]]  # has new verdict
    olds = [r[1] for r in rs]; news = [r[2] for r in rs]
    out['arms'][arm] = {'n': len(rs), 'old': prc(olds), 'new': prc(news),
                        'old_wss': wss(olds), 'new_wss': wss(news),
                        'tasks': sorted(set(r[0] for r in rs)),
                        'missing': sorted(set(r[0] for r in by_arm.get(arm, []) if not r[2]))}
    print(f"{arm:10} {len(rs):>3} {prc(olds):>12} {prc(news):>12} {wss(olds)!s:>7} {wss(news)!s:>7}  missing:{len(out['arms'][arm]['missing'])}")
json.dump(out, open('data/o1_intervention_regrade.json', 'w'), indent=1)
print('\nwrote data/o1_intervention_regrade.json')
