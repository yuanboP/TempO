#!/usr/bin/env python3
"""Master roster v2: original verdicts + regrade overlay + all exclusion lists.
Outputs data/scores_v2.jsonl (trial-level) and prints main table + leaderboard.
Verdict precedence: regrade overlay > original test-stdout verdict.
Exclusions: web-fetched contamination, plan/failed/nudged/hinted jobs (ablation or
invalid arms), frozen tasks (okhttp, pixijs), non-native scaffolds, non-Tier13 tasks.
"""
import json, glob, os, re, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

TIER13 = {'cement-generate-vars','cement-file-log','ibis-pyarrow-dataset','jinja-title-brackets',
 'lodash-by-iteratee','vue-stable-scoped-slots','composer-search','sphinx-type-alias-xref',
 'celery-gevent-terminate','svelte-style-directives','crystal-pg-codec-lookup',
 'redis-client-unblock','shapely-split-endpoint'}
NATIVE = {'codex','grok-build','claude-code'}
EXCLUDE_JOB = re.compile(r'plan|failed|nudged|hint|hreuse|-h[123]\b|-h[123]-|verify|oracle-check|regrade|v2check|probe|grokfx|3var|modal2')

def norm_model(m):
    m = (m or '').split('/')[-1].lower()
    return {'kindle-alpha-api':'GPT-5.6 Sol','gpt-5.6-sol':'GPT-5.6 Sol',
            'opal-alpha':'GPT-5.6 Luna','gpt-5.6-luna':'GPT-5.6 Luna',
            'nova-alpha':'GPT-5.6 Terra','terra-alpha':'GPT-5.6 Terra','gpt-5.6-terra':'GPT-5.6 Terra',
            'grok-4.5':'Grok-4.5','claude-opus-4-8':'Claude Opus 4.8','claude-sonnet-5':'Claude Sonnet 5',
            'claude-fable-5':'Claude Fable 5','claude-opus-5':'Claude Opus 5'}.get(m)

def stdout_verdict(td):
    try:
        s = open(td+'/verifier/test-stdout.txt', errors='replace').read()
        m = re.search(r'PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)', s)
        return {'PASS(efficient)':'PASS','FAIL(regressed)':'REG','FAIL(correctness)':'CORR'}[m.group(0)] if m else 'NV'
    except OSError:
        return None

# ---- overlay: trial path -> regraded verdict
overlay = {}
maps = {}
maps.update(json.load(open('data/_regrade_batch_map.json')))
maps.update(json.load(open('data/_regrade_cr_map.json')))
for name, orig in maps.items():
    if name.startswith('TOOBIG::'): continue
    if name.startswith('NOCHANGE::'):
        overlay[name.split('::')[2]] = 'CORR'; continue
    for job in ('regrade-batch3','regrade-cr','regrade-batch2'):
        g = glob.glob(f'jobs/{job}/{name}__*')
        if g:
            v = stdout_verdict(g[0])
            if v and v != 'NV': overlay[orig] = v
            break
cmap = json.load(open('data/_crystal_regrade_map.json'))
for name, orig in cmap.items():
    g = glob.glob(f'jobs/crystal-regrade/{name}__*')
    if g:
        v = stdout_verdict(g[0])
        if v and v != 'NV': overlay[orig] = v
for td, files in json.load(open('data/_crystal_agent_changes.json')).items():
    if not files: overlay[td] = 'CORR'
for r in json.load(open('data/regrade_jinja.json')):
    if r['new'] != 'ERROR':
        overlay[r['trial']] = {'PASS(efficient)':'PASS','FAIL(regressed)':'REG',
                               'FAIL(correctness)':'CORR'}[r['new']]

# ---- contamination: fetched-level trials
contaminated = {r['trial'] for r in json.load(open('data/web_contamination_audit.json'))
                if r['level'] == 'fetched'}

rows = []
stats = collections.Counter()
for cfg in glob.glob('jobs/*/*/config.json'):
    td = os.path.dirname(cfg)
    job = td.split('/')[1]
    if EXCLUDE_JOB.search(job): stats['x-job'] += 1; continue
    try: a = json.load(open(cfg)).get('agent') or {}
    except Exception: continue
    if a.get('name') not in NATIVE: stats['x-scaffold'] += 1; continue
    model = norm_model(a.get('model_name'))
    if not model: stats['x-model'] += 1; continue
    task = os.path.basename(td).split('__')[0].replace('perfprep-','')
    if task not in TIER13: stats['x-task'] += 1; continue
    if td in contaminated: stats['x-web'] += 1; continue
    v = overlay.get(td) or stdout_verdict(td)
    if v in (None, 'NV'): stats['x-nv'] += 1; continue
    reasoning = (a.get('kwargs') or {}).get('reasoning_effort') or 'default'
    rows.append({'model': model, 'reasoning': reasoning, 'task': task, 'verdict': v,
                 'trial': td, 'regraded': td in overlay})
    stats['kept'] += 1

with open('data/scores_v2.jsonl','w') as f:
    for r in rows: f.write(json.dumps(r)+'\n')
print('universe:', dict(stats), '\n')

# ---- main table per (model, reasoning): pass@any tasks, trial-level rot rate
cells = collections.defaultdict(lambda: {'tasks': collections.defaultdict(list), 'v': collections.Counter()})
for r in rows:
    c = cells[(r['model'], r['reasoning'])]
    c['tasks'][r['task']].append(r['verdict'])
    c['v'][r['verdict']] += 1

print(f"{'model':17} {'tier':7} {'tasks':>5} {'pass@any':>8} {'trialPASS':>9} {'REG':>4} {'CORR':>5} {'rot%':>5}")
lead = []
for (m, rz), c in sorted(cells.items()):
    ntask = len(c['tasks'])
    if ntask < 5: continue
    passed = sum(1 for vs in c['tasks'].values() if 'PASS' in vs)
    P, R, C = c['v']['PASS'], c['v']['REG'], c['v']['CORR']
    rot = 100*R/max(P+R,1)
    print(f'{m:17} {rz:7} {ntask:5} {passed:8} {P:9} {R:4} {C:5} {rot:4.0f}%')
    lead.append((m, rz, passed, ntask, rot))
print('\nLEADERBOARD (pass@any on Tier-13, cells with >=10 tasks):')
for m, rz, p, n, rot in sorted(lead, key=lambda x: -x[2]/max(x[3],1)):
    if n >= 10:
        print(f'  {m:17} {rz:7} {p:2}/{n:2} tasks  rot={rot:.0f}%')
