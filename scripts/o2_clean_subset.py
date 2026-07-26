"""O2: rot range + WSS on the 7 non-BURNED Tier-13 tasks.
Reconstruct per-(model,tier,task) new-epoch verdicts; validate against
data/table_final_standard.json before trusting the clean-subset split.
Aggregation: pass@any per task (P > R > C precedence).
"""
import json, glob, os, re, collections

TIER13 = ['celery-gevent-terminate','cement-file-log','cement-generate-vars',
 'composer-search','crystal-pg-codec-lookup','ibis-pyarrow-dataset',
 'jinja-title-brackets','lodash-by-iteratee','redis-client-unblock',
 'shapely-split-endpoint','sphinx-type-alias-xref','svelte-style-directives',
 'vue-stable-scoped-slots']
BURNED = {'jinja-title-brackets','lodash-by-iteratee','shapely-split-endpoint',
 'sphinx-type-alias-xref','svelte-style-directives','vue-stable-scoped-slots'}
JOBS = {  # scoring job -> (model, tier)
 'sol-med-clean19':('Sol','medium'),'solmed-clean':('Sol','medium'),
 'sol-high-clean19':('Sol','high'),'sol-xhigh-c13v2':('Sol','xhigh'),
 'sol-max-clean19':('Sol','max'),'solmax-clean':('Sol','max'),
 'solultra-clean':('Sol','ultra'),'solultra-refill':('Sol','ultra'),
 'terra-med-clean19':('Terra','medium'),'terramed-clean':('Terra','medium'),
 'terra-xhigh-clean15':('Terra','xhigh'),'terra-xhigh-clean19':('Terra','xhigh'),
 'terra-max-clean19':('Terra','max'),'terramax-clean':('Terra','max'),
 'terraultra-clean':('Terra','ultra'),'terraultra-refill':('Terra','ultra'),
 'luna-med-clean19':('Luna','medium'),'lunamed-clean':('Luna','medium'),
 'luna-xhigh-clean15':('Luna','xhigh'),'luna-xhigh-clean19':('Luna','xhigh'),
 'luna-max-clean19':('Luna','max'),'lunamax-clean':('Luna','max'),
 'lunaultra-clean':('Luna','ultra'),
 'fable5-med-tier1':('Fable','medium'),'fable5-high-19':('Fable','high'),
 'fable5-xhigh-19':('Fable','xhigh'),
 'opus5-med-19':('Opus5','medium'),'opus5-high-tier1':('Opus5','high'),
 'opus48-med-clean19':('Opus48','medium'),
 'sonnet5-med-clean19':('Sonnet5','medium'),'sonnet5-high-clean19':('Sonnet5','high'),
 'grok-medium-c13':('Grok','medium'),'grok-high-c13':('Grok','high'),
 'grok-low-c13':('Grok','low'),
}

def read_verdict(td):
    p = td + '/verifier/test-stdout.txt'
    if not os.path.exists(p):
        return None
    txt = open(p, errors='replace').read()
    m = (re.findall(r'"verdict":\s*"([^"]+)"', txt)
         or re.findall(r'VERDICT:\s*(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))', txt)
         or re.findall(r'^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))', txt, re.M))
    return m[-1] if m else None

# regrade verdict per original trial path
regrade = {}
maps = {}
for f in ['data/_regrade_batch_map.json','data/_regrade_cr_map.json',
          'data/_crystal_regrade_map.json','data/_regrade_o1_map.json']:
    try:
        maps.update({k:v for k,v in json.load(open(f)).items() if isinstance(v,str)})
    except FileNotFoundError:
        pass
micro_v = {}
for jd in ['regrade-batch2','regrade-batch3','regrade-cr','crystal-regrade','regrade-o1']:
    for td in glob.glob(f'jobs/{jd}/perfprep-*__*'):
        v = read_verdict(td)
        if v:
            micro_v[os.path.basename(td).split('__')[0]] = v
for micro, orig in maps.items():
    if micro.startswith('NOCHANGE'):
        regrade[micro.split('::',2)[2]] = 'FAIL(correctness)'
    elif micro in micro_v:
        regrade[orig] = micro_v[micro]

MODIFIED = {'celery-dbsetup','celery-gevent-terminate','cement-file-log',
 'cement-generate-vars','composer-search','ibis-pyarrow-dataset',
 'lodash-by-iteratee','numpy-ufunc-signatures','redis-client-unblock',
 'shapely-split-endpoint','sphinx-type-alias-xref','svelte-style-directives',
 'crystal-pg-codec-lookup','jinja-title-brackets'}

cell = collections.defaultdict(list)  # (model,tier,task) -> verdicts
for job,(model,tier) in JOBS.items():
    for td in glob.glob(f'jobs/{job}/perfprep-*__*'):
        stem = os.path.basename(td).split('__')[0].replace('perfprep-','')
        task = next((t for t in TIER13 if stem.startswith(t[:28])), None)
        if not task: continue
        if task in MODIFIED:
            v = regrade.get(td)          # only repaired-epoch verdicts valid
        else:
            v = read_verdict(td)         # oracle unchanged -> original verdict
        if v: cell[(model,tier,task)].append(v)

def best(vs):
    if any(v.startswith('PASS') for v in vs): return 'P'
    if any('regress' in v for v in vs): return 'R'
    return 'C'

# validate vs canonical, then clean-subset per model
canon = {(r['model'].split()[-1] if 'GPT' in r['model'] else r['model'], r['tier']): r
         for r in json.load(open('data/table_final_standard.json'))}
by_model = collections.defaultdict(lambda: {'all':[], 'clean':[]})
print(f"{'model':8}{'tier':8}{'mine P/R/C':>12}{'canon P/R/C':>13}")
for (model,tier), r in sorted(canon.items()):
    prc = collections.Counter()
    for task in TIER13:
        vs = cell.get((model,tier,task), [])
        if vs: prc[best(vs)] += 1
    mine = f"{prc['P']}/{prc['R']}/{prc['C']}"
    can = f"{r['P']}/{r['R']}/{r['C']}"
    flag = '' if mine == can else '  <<< MISMATCH'
    print(f"{model:8}{tier:8}{mine:>12}{can:>13}{flag}")
for (model,tier,task), vs in cell.items():
    b = best(vs)
    by_model[model]['all'].append((task,b))
    if task not in BURNED: by_model[model]['clean'].append((task,b))
print('\nclean-subset (7 tasks) pooled per model:')
for m,d in sorted(by_model.items()):
    for k in ['all','clean']:
        c = collections.Counter(b for _,b in d[k])
        P,R,C = c['P'],c['R'],c['C']
        rot = R/(P+R) if P+R else 0
        print(f"  {m:8}{k:6} P={P:3} R={R:3} C={C:3} rot={rot:.0%} wss={(P+.5*R)/max(1,P+R+C):.2f}")
