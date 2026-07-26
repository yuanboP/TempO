"""Does fetching the upstream source change the verdict?

Web *search* was disabled at the scaffold level, but raw network egress was
not, and 35% of trajectories ran curl/git-clone against the upstream project.
If those trials rot LESS, the reported rot rate is a lower bound and the
finding survives; if they rot the same, retrieval of the fix did not help.
Either way the paper has to state it, so measure it rather than assert it.
"""
import json, collections
from math import comb

net = json.load(open('data/network_audit.json'))
ver = json.load(open('data/trial_verdicts.json'))
rows = {r['trial']: r for r in json.load(open('data/stage_coding_targets.json'))}

def fisher(a, b, c, d):
    """Two-sided Fisher exact on [[a,b],[c,d]]."""
    n = a + b + c + d
    obs = comb(a + b, a) * comb(c + d, c)
    tot = comb(n, a + c)
    p = 0.0
    for i in range(0, min(a + b, a + c) + 1):
        j, k, l = a + b - i, a + c - i, d - a + i
        if j < 0 or k < 0 or l < 0:
            continue
        pr = comb(a + b, i) * comb(c + d, k)
        if pr <= obs:
            p += pr
    return min(1.0, p / tot)

grp = collections.defaultdict(collections.Counter)
for t, v in ver.items():
    fetched = t in net and net[t]['n_upstream'] > 0
    grp['fetched' if fetched else 'clean'][v] += 1

print(f'{"group":9}{"P":>4}{"R":>4}{"C":>4}{"n":>5}   rot    functional')
cells = {}
for k in ('clean', 'fetched'):
    c = grp[k]
    P, R, C = c['P'], c['R'], c['C']
    n = P + R + C
    rot = R / (P + R) if P + R else float('nan')
    cells[k] = (P, R)
    print(f'{k:9}{P:>4}{R:>4}{C:>4}{n:>5}  {rot:5.0%}   {(P+R)/n:5.0%}' if n else k)

(cP, cR), (fP, fR) = cells['clean'], cells['fetched']
if min(cP, cR, fP, fR) >= 0:
    p = fisher(cP, cR, fP, fR)
    print(f'\nPass vs Regressed, clean vs fetched: Fisher exact p = {p:.3f}')
    print('  clean   rot %.0f%%   fetched rot %.0f%%'
          % (100 * cR / (cP + cR), 100 * fR / (fP + fR)))

# how much of the resolvable pool is affected
tot = len(ver)
aff = sum(1 for t in ver if t in net and net[t]['n_upstream'] > 0)
print(f'\nresolvable-verdict pool: {tot} trials, {aff} ({aff/tot:.0%}) fetched upstream')

by_model = collections.defaultdict(lambda: [0, 0])
for t in ver:
    m = rows[t]['model']
    by_model[m][1] += 1
    if t in net and net[t]['n_upstream'] > 0:
        by_model[m][0] += 1
print('\nupstream fetch rate by model (resolvable pool):')
for m, (a, b) in sorted(by_model.items(), key=lambda kv: -kv[1][0] / max(1, kv[1][1])):
    print(f'  {m:22} {a:3}/{b:3}  {a/b:4.0%}')
