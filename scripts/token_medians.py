"""Median output tokens per reasoning tier, read from each trial's own result.json.
Emits data/token_medians.json so the paper's token figures are reproducible.
"""
import json, glob, re, statistics, os

JOBS = {'medium': ['terra-med-clean19', 'terramed-clean'],
        'high':   [],
        'xhigh':  ['terra-xhigh-clean15', 'terra-xhigh-clean19'],
        'ultra':  ['terraultra-clean', 'terraultra-refill'],
        'max':    ['terra-max-clean19', 'terramax-clean']}
PAT_V = re.compile(r'"verdict":\s*"(PASS[^"]*|FAIL[^"]*)"'
                   r'|VERDICT:?\s+(PASS\(efficient\)|FAIL\([a-z]+\))'
                   r'|^(PASS\(efficient\)|FAIL\([a-z]+\))', re.M)

def tokens(td):
    try:
        m = re.search(r'"n_output_tokens":\s*(\d+)', open(td + '/result.json').read())
    except OSError:
        return None
    return int(m.group(1)) if m else None

def verdict(td):
    p = td + '/verifier/test-stdout.txt'
    if not os.path.exists(p):
        return None
    ms = PAT_V.findall(open(p, errors='replace').read())
    if not ms:
        return None
    a, b, c = ms[-1]
    return a or b or c

out = {}
for tier, jobs in JOBS.items():
    vals = [t for j in jobs for td in glob.glob(f'jobs/{j}/perfprep-*__*')
            if (t := tokens(td))]
    if vals:
        out[tier] = {'n': len(vals), 'median': int(statistics.median(vals))}
        print(f'{tier:7} n={len(vals):3} median={out[tier]["median"]:6}')

pas, fail = [], []
for jobs in JOBS.values():
    for j in jobs:
        for td in glob.glob(f'jobs/{j}/perfprep-*__*'):
            t, v = tokens(td), verdict(td)
            if t and v:
                (pas if v.startswith('PASS') else fail).append(t)
out['by_outcome'] = {'pass_median': int(statistics.median(pas)), 'pass_n': len(pas),
                     'fail_median': int(statistics.median(fail)), 'fail_n': len(fail)}
print('pass median %d (n=%d) | fail median %d (n=%d)'
      % (out['by_outcome']['pass_median'], len(pas),
         out['by_outcome']['fail_median'], len(fail)))
json.dump(out, open('data/token_medians.json', 'w'), indent=1)
