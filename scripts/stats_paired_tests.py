"""Paired tests for the eight-task server-search-free instruction ladder.

Per task the statistic is the number of runs passed (0/1/2). Tests are
two-sided Wilcoxon, Holm-corrected across the three treated arms.
"""
import json
from scipy import stats

from pool24_map import EXCLUDED

d = json.load(open('data/o1_wave_verdicts.json'))
TASKS = sorted(
    {t for outcomes in d.values() for t in outcomes}
    - EXCLUDED
    - {"composer-search"}
)
ARMS = {'baseline':   ['terra-med-clean19', 'terramed-clean'],
        'generic':    ['terra-med-h1', 'terra-med-h1-k2'],
        'process':    ['terra-med-h2', 'terra-med-h2-k2'],
        'cost-envelope': ['terra-med-h3', 'terra-med-h3-k2']}

def passes(jobs):
    return {t: sum(1 for j in jobs if (d[j].get(t) or '').startswith('PASS')) for t in TASKS}

base = passes(ARMS['baseline'])
print(f"{'arm':16}{'passes/16':>10}{'better':>8}{'worse':>7}{'W':>7}{'p (2-sided)':>13}")
raw = {}
for name in ['generic', 'process', 'cost-envelope']:
    arm = passes(ARMS[name])
    b = [base[t] for t in TASKS]; a = [arm[t] for t in TASKS]
    diff = [x - y for x, y in zip(a, b)]
    w = stats.wilcoxon(a, b, zero_method='wilcox')       # two-sided
    raw[name] = w.pvalue
    print(f"{name:16}{sum(a):>5}/{2*len(TASKS):<4}{sum(1 for x in diff if x>0):>8}"
          f"{sum(1 for x in diff if x<0):>7}{w.statistic:>7.1f}{w.pvalue:>13.4f}")
print(f"{'baseline':16}{sum(base.values()):>5}/{2*len(TASKS):<4}")

# Holm correction across the three treated arms
order = sorted(raw.items(), key=lambda kv: kv[1])
m = len(order); holm = {}; prev = 0
for i, (k, p) in enumerate(order):
    prev = holm[k] = max(prev, min(1.0, (m - i) * p))
print('\nHolm-corrected:', {k: round(v, 4) for k, v in holm.items()})
json.dump({'raw': raw, 'holm': holm}, open('data/ladder_stats.json', 'w'), indent=1)
