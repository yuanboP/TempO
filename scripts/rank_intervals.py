"""Rank intervals over the leaderboard's actual unit: a model at a reasoning tier.

The noise floor was measured on exactly this unit -- five pairs of runs that
repeated one model-tier configuration with nothing changed, swinging 0, 1, 1, 2
and 3 tasks out of 13. We resample each cell from that empirical distribution.
"""
import json, random, collections

random.seed(13)
SWINGS = [0, 1, 1, 2, 3]
B = 20000

cells = [r for r in json.load(open('data/table_final_standard.json'))
         if 'Grok' not in r['model']]
name = {id(c): f"{c['model']} / {c['tier']}" for c in cells}
point = {name[id(c)]: (c['P'] + 0.5 * c['R']) / c['n'] for c in cells}
order0 = sorted(point, key=lambda k: -point[k])

ranks = collections.defaultdict(list)
for _ in range(B):
    score = {}
    for c in cells:
        d = random.choice(SWINGS) * random.choice((-1, 1))
        p = min(max(c['P'] + d, 0), c['n'])
        r_ = min(max(c['R'] - d, 0), c['n'] - p)
        score[name[id(c)]] = (p + 0.5 * r_) / c['n']
    for i, k in enumerate(sorted(score, key=lambda x: -score[x])):
        ranks[k].append(i + 1)

N = len(cells)
print(f'{"model / tier":30}{"WSS":>6}{"rank":>6}   95% rank interval')
for k in order0:
    rs = sorted(ranks[k])
    print(f'{k:30}{point[k]:>6.2f}{order0.index(k)+1:>6}   {rs[int(.025*B)]}--{rs[int(.975*B)]}')
top = [k for k in point if sorted(ranks[k])[int(.025 * B)] == 1]
bot = [k for k in point if sorted(ranks[k])[int(.975 * B)] == N]
print(f'\n{N} model-tier configurations')
print(f'configurations whose interval includes rank 1: {len(top)}')
print(f'  {", ".join(sorted(top))}')
print(f'configurations that can finish last: {len(bot)}')
# how wide is the median interval?
w = sorted(sorted(ranks[k])[int(.975*B)] - sorted(ranks[k])[int(.025*B)] + 1 for k in point)
print(f'median interval width: {w[len(w)//2]} of {N} positions')
