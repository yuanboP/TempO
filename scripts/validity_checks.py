"""Two validity results the paper states, recomputed from artifacts.

1. Oracle determinism: reference-calibration constants must be identical across
   independently provisioned grading runs (the cross-machine-replay attack).
2. Intervention cost: does the cost-envelope prompt trade functional
   correctness for efficiency, as security/style prompts are reported to?
"""
import glob, os, re, json, collections

T13 = {'celery-gevent-terminate', 'cement-file-log', 'cement-generate-vars',
       'composer-search', 'crystal-pg-codec-lookup', 'ibis-pyarrow-dataset',
       'jinja-title-brackets', 'lodash-by-iteratee', 'redis-client-unblock',
       'shapely-split-endpoint', 'sphinx-type-alias-xref',
       'svelte-style-directives', 'vue-stable-scoped-slots'}

PAT = re.compile(r'"(expected[A-Za-z_]*|calibration[A-Za-z_]*)":\s*([0-9]+)')
by = collections.defaultdict(lambda: collections.defaultdict(set))
runs = collections.Counter()
for td in glob.glob('jobs/*/perfprep-*__*'):
    p = td + '/verifier/test-stdout.txt'
    if not os.path.exists(p):
        continue
    stem = os.path.basename(td).split('__')[0].replace('perfprep-', '')
    t = next((x for x in T13 if stem.startswith(x[:26])), None)
    if not t:
        continue
    hits = PAT.findall(open(p, errors='replace').read())
    if not hits:
        continue
    runs[t] += 1
    for k, v in hits:
        by[t][k].add(int(v))

tasks = [t for t in by if runs[t] >= 5]
stable = sum(1 for t in tasks for vals in by[t].values() if len(vals) == 1)
drift = sum(1 for t in tasks for vals in by[t].values() if len(vals) > 1)
print(f'[1] determinism: {len(tasks)} headline tasks graded >=5 times '
      f'(max {max(runs.values())}); {stable} calibration constants identical, {drift} differing')

d = json.load(open('data/o1_wave_verdicts.json'))
ARMS = {'baseline': ['terra-med-clean19', 'terramed-clean'],
        'generic': ['terra-med-h1', 'terra-med-h1-k2'],
        'process': ['terra-med-h2', 'terra-med-h2-k2'],
        'cost-envelope': ['terra-med-h3', 'terra-med-h3-k2']}
print('[2] intervention cost (functional correctness = pass + regressed):')
for name, jobs in ARMS.items():
    P = R = C = 0
    for j in jobs:
        for v in d[j].values():
            if not v:
                continue
            if v.startswith('PASS'): P += 1
            elif 'regress' in v:     R += 1
            else:                    C += 1
    print(f'    {name:15} pass {P:2}  functional {P+R}/{P+R+C}')
