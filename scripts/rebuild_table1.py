"""Rebuild Table 1 from released artifacts alone, and diff it against the
canonical scoreboard. This is what makes "a third party can check every number"
true: it names, per cell, which jobs feed it and whether each trial's verdict is
re-adjudicated or natively post-boundary.
"""
import json, glob, os, re, collections, datetime, sys

EPOCH = datetime.datetime(2026, 7, 24, 21, 17).timestamp()
TIER13 = ['celery-gevent-terminate', 'cement-file-log', 'cement-generate-vars',
          'composer-search', 'crystal-pg-codec-lookup', 'ibis-pyarrow-dataset',
          'jinja-title-brackets', 'lodash-by-iteratee', 'redis-client-unblock',
          'shapely-split-endpoint', 'sphinx-type-alias-xref',
          'svelte-style-directives', 'vue-stable-scoped-slots']
UNMODIFIED = {'vue-stable-scoped-slots'}
PAT = re.compile(r'"verdict":\s*"(PASS[^"]*|FAIL[^"]*)"'
                 r'|VERDICT:?\s+(PASS\(efficient\)|FAIL\([a-z]+\))'
                 r'|^(PASS\(efficient\)|FAIL\([a-z]+\))', re.M)

# cell -> jobs. Released so the mapping is auditable rather than implicit.
CELLS = {
 ('GPT-5.6 Sol', 'medium'): ['sol-med-clean19', 'solmed-clean'],
 ('GPT-5.6 Sol', 'xhigh'):  ['sol-xhigh-c13v2'],
 ('GPT-5.6 Sol', 'ultra'):  ['solultra-clean', 'solultra-refill'],
 ('GPT-5.6 Sol', 'max'):    ['sol-max-clean19', 'solmax-clean'],
 ('GPT-5.6 Terra', 'medium'): ['terra-med-clean19', 'terramed-clean'],
 ('GPT-5.6 Terra', 'xhigh'):  ['terra-xhigh-clean15', 'terra-xhigh-clean19'],
 ('GPT-5.6 Terra', 'ultra'):  ['terraultra-clean', 'terraultra-refill'],
 ('GPT-5.6 Terra', 'max'):    ['terra-max-clean19', 'terramax-clean'],
 ('GPT-5.6 Luna', 'medium'):  ['luna-med-clean19', 'lunamed-clean'],
 ('GPT-5.6 Luna', 'xhigh'):   ['luna-xhigh-clean15', 'luna-xhigh-clean19'],
 ('GPT-5.6 Luna', 'ultra'):   ['lunaultra-clean'],
 ('GPT-5.6 Luna', 'max'):     ['luna-max-clean19', 'lunamax-clean'],
 ('Claude Fable 5', 'medium'): ['fable5-med-tier1'],
 ('Claude Fable 5', 'high'):   ['fable5-high-19'],
 ('Claude Opus 5', 'medium'):  ['opus5-med-19'],
 ('Claude Opus 5', 'high'):    ['opus5-high-tier1'],
 ('Claude Sonnet 5', 'medium'):['sonnet5-med-clean19'],
 ('Claude Sonnet 5', 'high'):  ['sonnet5-high-clean19'],
 ('Claude Opus 4.8', 'medium'):['opus48-med-clean19'],
}

def raw(td):
    p = td + '/verifier/test-stdout.txt'
    if not os.path.exists(p):
        return None, 0
    ms = PAT.findall(open(p, errors='replace').read())
    if not ms:
        return None, os.path.getmtime(p)
    a, b, c = ms[-1]
    return (a or b or c), os.path.getmtime(p)

maps = {}
for f in ['data/_regrade_batch_map.json', 'data/_regrade_cr_map.json',
          'data/_crystal_regrade_map.json', 'data/_regrade_o1_map.json']:
    maps.update(json.load(open(f)))
micro = {}
for jd in ['regrade-batch2', 'regrade-batch3', 'regrade-cr', 'crystal-regrade',
           'regrade-o1', 'regrade-o1b', 'regrade-o1c']:
    for td in glob.glob(f'jobs/{jd}/perfprep-*__*'):
        v, _ = raw(td)
        if v:
            micro[os.path.basename(td).split('__')[0]] = v
repaired = {}
for m, o in maps.items():
    if not isinstance(o, str):
        continue
    if m.startswith('NOCHANGE'):
        repaired[m.split('::', 2)[2]] = 'FAIL(correctness)'
    elif o.startswith('jobs/') and m in micro:
        repaired[o] = micro[m]

canon = {(r['model'], r['tier']): r for r in json.load(open('data/table_final_standard.json'))}
print(f"{'cell':34}{'rebuilt P/R/C':>14}{'canonical':>11}{'src':>6}")
match = miss = 0
out = {}
for (model, tier), jobs in sorted(CELLS.items()):
    per, prov = {}, collections.Counter()
    for j in jobs:
        for td in glob.glob(f'jobs/{j}/perfprep-*__*'):
            stem = os.path.basename(td).split('__')[0].replace('perfprep-', '')
            task = next((t for t in TIER13 if stem.startswith(t[:26])), None)
            if not task:
                continue
            v = repaired.get(td)
            src = 'regrade'
            if v is None:
                rv_, mt = raw(td)
                if task in UNMODIFIED or mt > EPOCH:
                    v, src = rv_, 'native'
            if not v:
                continue
            prov[src] += 1
            # pass@any within the cell
            rank = {'PASS': 3, 'FAIL(regressed)': 2}.get(v.split('(')[0] if v.startswith('PASS') else v, 1)
            if task not in per or rank > per[task][0]:
                per[task] = (rank, v)
    P = sum(1 for _, v in per.values() if v.startswith('PASS'))
    R = sum(1 for _, v in per.values() if 'regress' in v)
    C = len(per) - P - R
    c = canon.get((model, tier))
    ok = c and (P, R, C) == (c['P'], c['R'], c['C'])
    match += bool(ok); miss += (not ok)
    cn = f"{c['P']}/{c['R']}/{c['C']}" if c else '--'
    print(f'{model+" "+tier:34}{f"{P}/{R}/{C}":>14}{cn:>11}{"".join(k[0] for k in prov):>6}'
          + ('' if ok else '   <<'))
    out[f'{model}|{tier}'] = {'P': P, 'R': R, 'C': C, 'provenance': dict(prov)}
json.dump(out, open('data/table1_rebuilt.json', 'w'), indent=1)
print(f'\n{match} of {match+miss} cells reproduce exactly from released artifacts.')
