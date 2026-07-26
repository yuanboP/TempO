"""Rank intervals from the EMPIRICAL run-to-run noise, not from its maximum.

Five pairs of runs repeated a configuration with nothing changed; the observed
pass-count swings were 0, 1, 1, 2 and 3 tasks out of 13. We resample per
model-tier cell from that empirical distribution (random sign) rather than from
a uniform band at its maximum, which would triple the variance.
"""
import json, random, collections

random.seed(13)
SWINGS = [0, 1, 1, 2, 3]      # measured, absolute, out of 13 tasks
NTASK, B = 13, 20000

rows = [r for r in json.load(open('data/table_final_standard.json'))
        if 'Grok' not in r['model']]
cells = collections.defaultdict(list)
for r in rows:
    cells[r['model']].append(r)
models = sorted(cells)
point = {m: sum(c['P'] + 0.5 * c['R'] for c in cs) / sum(c['n'] for c in cs)
         for m, cs in cells.items()}
order0 = sorted(models, key=lambda m: -point[m])

ranks = collections.defaultdict(list)
for _ in range(B):
    score = {}
    for m, cs in cells.items():
        P = R = n = 0
        for c in cs:
            d = random.choice(SWINGS) * random.choice((-1, 1))
            p = min(max(c['P'] + d, 0), c['n'])
            r_ = min(max(c['R'] - d, 0), c['n'] - p)
            P += p; R += r_; n += c['n']
        score[m] = (P + 0.5 * R) / n
    for i, m in enumerate(sorted(models, key=lambda x: -score[x])):
        ranks[m].append(i + 1)

print(f'{"model":18}{"WSS":>6}{"rank":>6}   95% rank interval')
for m in order0:
    rs = sorted(ranks[m])
    print(f'{m:18}{point[m]:>6.2f}{order0.index(m)+1:>6}   {rs[int(.025*B)]}--{rs[int(.975*B)]}')
can_top = sum(1 for m in models if sorted(ranks[m])[int(.025 * B)] == 1)
never_top = [m for m in models if sorted(ranks[m])[int(.025 * B)] > 1]
print(f'\nmodels whose interval includes rank 1: {can_top} of {len(models)}')
print('models that cannot reach rank 1:', ', '.join(never_top))
sep = [(a, b) for a in models for b in models
       if point[a] - point[b] > 0.10]
print(f'pairs separated by more than 0.10 WSS: {len(sep)}')
