"""Per-task verdict counts on the HEADLINE pool only (scoring jobs, no ablation
arms), so the contamination split and the per-task decomposition cannot be
contaminated by treatment.
"""
import json, glob, os, re, collections, datetime

EPOCH = datetime.datetime(2026, 7, 24, 21, 17).timestamp()

import sys; sys.path.insert(0, 'scripts')
from pool24_map import EXCLUDED     # one source of truth for what is scored

TIER13 = [t for t in
 ['celery-gevent-terminate','cement-file-log','cement-generate-vars',
  'composer-search','crystal-pg-codec-lookup','ibis-pyarrow-dataset',
  'jinja-title-brackets','lodash-by-iteratee','redis-client-unblock',
  'shapely-split-endpoint','sphinx-type-alias-xref','svelte-style-directives',
  'vue-stable-scoped-slots']
 if t not in EXCLUDED]
SCORING = ['sol-med-clean19','solmed-clean','sol-high-clean19','sol-xhigh-c13v2',
 'sol-max-clean19','solmax-clean','solultra-clean','solultra-refill',
 'terra-med-clean19','terramed-clean','terra-xhigh-clean15','terra-xhigh-clean19',
 'terra-max-clean19','terramax-clean','terraultra-clean','terraultra-refill',
 'luna-med-clean19','lunamed-clean','luna-xhigh-clean15','luna-xhigh-clean19',
 'luna-max-clean19','lunamax-clean','lunaultra-clean','fable5-med-tier1',
 'fable5-high-19','fable5-xhigh-19','opus5-med-19','opus5-high-tier1',
 'opus48-med-clean19','sonnet5-med-clean19','sonnet5-high-clean19',
 ]  # Grok-4.5 is reported separately and is excluded from this pool
# Runs superseded by a search-disabled re-run are dropped here too, so the
# contamination split is not itself computed on contaminated trials.
SCORING = [j for j in SCORING
          if j not in json.load(open('data/excluded_runs.json'))['superseded_by']]
UNMODIFIED = {'vue-stable-scoped-slots'}
PAT = re.compile(r'"verdict":\s*"(PASS[^"]*|FAIL[^"]*)"'
                 r'|VERDICT:?\s+(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))'
                 r'|^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))', re.M)

def rv(td):
    p = td + '/verifier/test-stdout.txt'
    if not os.path.exists(p): return None
    ms = PAT.findall(open(p, errors='replace').read())
    if not ms: return None
    a, b, c = ms[-1]; return a or b or c

maps = {}
# _regrade_jinsvelte_map: the 2026-07-27 re-adjudication of jinja and svelte,
# whose pre-boundary verdicts the epoch rule had been discarding (14 and 1
# matrix cells). Later maps win on key collision, which is what we want -- the
# newest adjudication under the repaired oracle supersedes an earlier one.
for f in ['data/_regrade_batch_map.json','data/_regrade_cr_map.json',
          'data/_crystal_regrade_map.json','data/_regrade_o1_map.json',
          'data/_regrade_jinsvelte_map.json']:
    maps.update(json.load(open(f)))
micro = {}
for jd in ['regrade-batch2','regrade-batch3','regrade-cr','crystal-regrade',
           'regrade-o1','regrade-o1b','regrade-o1c','regrade-jinsvelte']:
    for td in glob.glob(f'jobs/{jd}/perfprep-*__*'):
        v = rv(td)
        if v: micro[os.path.basename(td).split('__')[0]] = v
repaired = {}
for m, o in maps.items():
    if not isinstance(o, str): continue
    if m.startswith('NOCHANGE'): repaired[m.split('::',2)[2]] = 'FAIL(correctness)'
    elif o.startswith('jobs/') and m in micro: repaired[o] = micro[m]

per = collections.defaultdict(collections.Counter)
for j in SCORING:
    for td in glob.glob(f'jobs/{j}/perfprep-*__*'):
        stem = os.path.basename(td).split('__')[0].replace('perfprep-','')
        task = next((t for t in TIER13 if stem.startswith(t[:26])), None)
        if not task: continue
        # repaired verdict when the trial was re-adjudicated; otherwise the
        # trial's own verdict, but only if it was graded after the oracle
        # boundary (2026-07-24 21:17) so no pre-repair verdict can leak in.
        v = repaired.get(td)
        if v is None:
            vp = td + '/verifier/test-stdout.txt'
            if task in UNMODIFIED or (os.path.exists(vp) and os.path.getmtime(vp) > EPOCH):
                v = rv(td)
        if v: per[task]['P' if v.startswith('PASS') else 'R' if 'regress' in v else 'C'] += 1

BURNED = {'jinja-title-brackets','lodash-by-iteratee','shapely-split-endpoint',
          'sphinx-type-alias-xref','svelte-style-directives','vue-stable-scoped-slots'}
RISKY = {'celery-gevent-terminate','redis-client-unblock'}
print(f'{"task":26}{"P":>4}{"R":>4}{"C":>4}   rot')
grp = {'clean':[0,0],'risky':[0,0],'burned':[0,0]}
for t in TIER13:
    c = per[t]; P, R, C = c['P'], c['R'], c['C']
    rot = f'{R/(P+R):.0%}' if P+R else 'n/a'
    print(f'{t:26}{P:>4}{R:>4}{C:>4}  {rot:>5}')
    k = 'burned' if t in BURNED else 'risky' if t in RISKY else 'clean'
    grp[k][0] += P; grp[k][1] += R
print()
for k,(P,R) in grp.items():
    print(f'{k:7} P={P:3} R={R:3} rot={R/(P+R):.0%}' if P+R else f'{k}: none')
P = sum(v[0] for v in grp.values()); R = sum(v[1] for v in grp.values())
print(f'{f"all {len(TIER13)}":7} P={P:3} R={R:3} rot={R/(P+R):.0%}')
tot = sum(sum(c.values()) for c in per.values())
print('\nheadline pool trials:', tot)
vals = [(t, per[t]['R']/(per[t]['P']+per[t]['R'])) for t in TIER13 if per[t]['P']+per[t]['R']]
print('tasks with rot=0:', sum(1 for _,v in vals if v==0),
      '| rot=100%:', sum(1 for _,v in vals if v==1),
      '| between:', sum(1 for _,v in vals if 0<v<1), '| n with correct solutions:', len(vals))
json.dump({t: dict(per[t]) for t in TIER13}, open('data/per_task_headline.json','w'), indent=1)
