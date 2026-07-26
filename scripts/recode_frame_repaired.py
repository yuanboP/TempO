"""Re-derive the mechanism-analysis frame under repaired oracles.
The per-trajectory CODE (what the agent did) is unchanged; what changes is
which trajectories count as failures. Keep only trajectories whose repaired
verdict is a failure.
"""
import json, glob, os, re, collections

PAT = re.compile(r'"verdict":\s*"(PASS[^"]*|FAIL[^"]*)"'
                 r'|VERDICT:?\s+(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))'
                 r'|^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))', re.M)

def rv(td):
    p = td + '/verifier/test-stdout.txt'
    if not os.path.exists(p):
        return None
    ms = PAT.findall(open(p, errors='replace').read())
    if not ms:
        return None
    a, b, c = ms[-1]
    return a or b or c

maps = {}
for f in ['data/_regrade_batch_map.json', 'data/_regrade_cr_map.json',
          'data/_crystal_regrade_map.json', 'data/_regrade_o1_map.json']:
    maps.update(json.load(open(f)))
micro = {}
for jd in ['regrade-batch2', 'regrade-batch3', 'regrade-cr', 'crystal-regrade',
           'regrade-o1', 'regrade-o1b', 'regrade-o1c']:
    for td in glob.glob(f'jobs/{jd}/perfprep-*__*'):
        v = rv(td)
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

JOBS = {'medium': ['terra-med-clean19', 'terramed-clean'],
        'xhigh':  ['terra-xhigh-clean15', 'terra-xhigh-clean19'],
        'max':    ['terra-max-clean19', 'terramax-clean']}
UNMODIFIED = {'vue-stable-scoped-slots'}    # oracle unchanged across the epoch

def verdicts(task, tier):
    out = []
    for j in JOBS[tier]:
        for td in glob.glob(f'jobs/{j}/perfprep-{task}__*'):
            v = rv(td) if task in UNMODIFIED else repaired.get(td)
            if v:
                out.append(v)
    return out

prim = json.load(open('data/f_taxonomy.json'))['records']
sec = {}
for f in ['data/second_coding_A.json', 'data/second_coding_B.json']:
    for r in json.load(open(f)):
        sec[(r['task'], r['tier'])] = r['code']

kept, dropped, unknown = [], [], []
for r in prim:
    vs = verdicts(r['task'], r['tier'])
    if not vs:
        unknown.append(r); continue
    if any(v.startswith('PASS') for v in vs):
        dropped.append((r, vs)); continue
    kept.append(r)

def dist(rs):
    c = collections.Counter(x['code'] for x in rs)
    n = len(rs); f1 = c['F1']
    return c, n, (n - f1) / n if n else 0

c, n, share = dist(kept)
print(f'frame under repaired oracles: {n} failing trajectories '
      f'(was {len(prim)}); dropped {len(dropped)} now-passing, {len(unknown)} unresolved')
print('  codes:', dict(c), f'-> seen-but-unused {share:.0%}')
print('  dropped:', sorted({r["task"] for r, _ in dropped}))
if unknown:
    print('  unresolved:', sorted({r["task"] for r in unknown}))

# second-coder view on the same frame
sk = [sec[(r['task'], r['tier'])] for r in kept if (r['task'], r['tier']) in sec]
if sk:
    c2 = collections.Counter(sk)
    print('  second coder on same frame:', dict(c2),
          f'-> {(len(sk)-c2["F1"])/len(sk):.0%}')

# agreement on the repaired frame
pairs = [(r['code'], sec[(r['task'], r['tier'])]) for r in kept
         if (r['task'], r['tier']) in sec]
if pairs:
    a = [x for x, _ in pairs]; b = [y for _, y in pairs]
    m = len(pairs)
    def kappa(a, b):
        cats = sorted(set(a) | set(b))
        pa = sum(1 for x, y in zip(a, b) if x == y) / m
        pe = sum((a.count(k)/m) * (b.count(k)/m) for k in cats)
        return pa, (pa - pe) / (1 - pe)
    pa4, k4 = kappa(a, b)
    a2 = ['F1' if x == 'F1' else 'F2-4' for x in a]
    b2 = ['F1' if x == 'F1' else 'F2-4' for x in b]
    pa2, k2 = kappa(a2, b2)
    print(f'  agreement on repaired frame (n={m}): 4-way {pa4:.0%} k={k4:.2f} | '
          f'binary {pa2:.0%} k={k2:.2f}')
json.dump({'kept': kept, 'dropped': [r for r, _ in dropped]},
          open('data/f_taxonomy_repaired.json', 'w'), indent=1)
