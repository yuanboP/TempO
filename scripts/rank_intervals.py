"""Propagate the measured run-to-run noise floor into per-model rank intervals.
Bootstrap over tasks, then perturb each cell by the observed +/-3-task swing,
and report the range of ranks each model can occupy.
"""
import json, random, collections

random.seed(13)
NOISE = 3          # tasks; measured from five repeat pairs (see paper)
NTASK = 13
B = 5000

rows = [r for r in json.load(open('data/table_final_standard.json'))
        if 'Grok' not in r['model']]
agg = {}
for r in rows:
    a = agg.setdefault(r['model'], [0, 0, 0])
    a[0] += r['P']; a[1] += r['R']; a[2] += r['n']
models = sorted(agg)

def wss(P, R, n):
    return (P + 0.5 * R) / n

ranks = collections.defaultdict(list)
for _ in range(B):
    scores = {}
    for m in models:
        P, R, n = agg[m]
        cells = n / NTASK                       # how many model-tier cells feed this row
        # each cell can move by up to NOISE tasks in either direction
        shift = sum(random.randint(-NOISE, NOISE) for _ in range(int(round(cells))))
        Pp = min(max(P + shift, 0), n)
        Rp = min(max(R - shift, 0), n - Pp)
        scores[m] = wss(Pp, Rp, n)
    order = sorted(models, key=lambda m: -scores[m])
    for i, m in enumerate(order):
        ranks[m].append(i + 1)

print(f'{"model":18}{"WSS":>6}{"rank":>6}   possible rank (95%)')
point = {m: wss(*agg[m]) for m in models}
for m in sorted(models, key=lambda x: -point[x]):
    rs = sorted(ranks[m])
    lo, hi = rs[int(.025 * B)], rs[int(.975 * B)]
    obs = sorted(models, key=lambda x: -point[x]).index(m) + 1
    print(f'{m:18}{point[m]:>6.2f}{obs:>6}   {lo}--{hi}')
print(f'\nnoise floor used: +/-{NOISE} tasks per cell, {B} resamples')
