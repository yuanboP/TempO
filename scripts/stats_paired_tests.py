import json, itertools
from scipy import stats

d = json.load(open('data/o1_wave_verdicts.json'))
S = {'PASS(efficient)': 1.0, 'FAIL(regressed)': 0.5}
def score(v): return S.get(v, 0.0)
TASKS = sorted({t for w in d.values() for t in w})

def arm(jobs):
    out = {}
    for t in TASKS:
        vs = [d[j].get(t) for j in jobs if d[j].get(t)]
        if vs: out[t] = sum(score(v) for v in vs) / len(vs)
    return out

base = arm(['terra-med-clean19', 'terramed-clean'])
h3   = arm(['terra-med-h3', 'terra-med-h3-k2'])
h1   = arm(['terra-med-h1', 'terra-med-h1-k2'])
common = [t for t in TASKS if t in base and t in h3]
b = [base[t] for t in common]; h = [h3[t] for t in common]
print('paired tasks:', len(common))
print('baseline mean WSS %.3f   H3 mean WSS %.3f' % (sum(b)/len(b), sum(h)/len(h)))
diff = [x - y for x, y in zip(h, b)]
print('improved:', sum(1 for x in diff if x > 0), 'worse:', sum(1 for x in diff if x < 0),
      'tied:', sum(1 for x in diff if x == 0))
try:
    w = stats.wilcoxon(h, b, alternative='greater', zero_method='wilcox')
    print('Wilcoxon signed-rank (H3 > baseline): W=%.1f  p=%.4f' % (w.statistic, w.pvalue))
except Exception as e:
    print('wilcoxon err', e)
# also exact binomial sign test on non-tied pairs
nz = [x for x in diff if x != 0]
sg = stats.binomtest(sum(1 for x in nz if x > 0), len(nz), 0.5, alternative='greater')
print('sign test: %d/%d improved, p=%.4f' % (sum(1 for x in nz if x>0), len(nz), sg.pvalue))
# H1 vs baseline too
commonh1 = [t for t in TASKS if t in base and t in h1]
b1 = [base[t] for t in commonh1]; a1 = [h1[t] for t in commonh1]
w1 = stats.wilcoxon(a1, b1, alternative='greater', zero_method='wilcox')
print('H1 vs base: W=%.1f p=%.4f (n=%d)' % (w1.statistic, w1.pvalue, len(commonh1)))
