"""Cohen's kappa between the first stage coding and a blind second coding.

The second coder is a different model family, given the same protocol and the
same record streams but none of the first labels. Reported two ways: the full
six-way stage label, and the binary split the paper's claim actually rests on
(any visible awareness vs none).
"""
import json, glob, os, re, subprocess, collections, sys

STAGES = ['plan', 'early', 'mid', 'late', 'final', 'none']


def kappa(pairs, cats):
    n = len(pairs)
    if not n:
        return float('nan'), 0.0
    obs = sum(1 for a, b in pairs if a == b) / n
    ca = collections.Counter(a for a, _ in pairs)
    cb = collections.Counter(b for _, b in pairs)
    exp = sum((ca[c] / n) * (cb[c] / n) for c in cats)
    return (obs - exp) / (1 - exp) if exp < 1 else float('nan'), obs


def fetch(run_id):
    x = json.loads(subprocess.run(['nodus', 'runs', 'get', '--run', run_id],
                                  capture_output=True, text=True,
                                  timeout=120).stdout)['run']
    def parse(s):
        m = re.search(r'\[\s*\{.*\}\s*\]', s or '', re.S)
        try:
            return json.loads(m.group(0)) if m else None
        except Exception:
            return None
    d = parse(str(x.get('finalOutput') or ''))
    if d is None:
        for a in (x.get('artifacts') or []):
            if a.get('status') != 'available':
                continue
            u = json.loads(subprocess.run(
                ['nodus', 'runs', 'artifact', '--run', run_id,
                 '--artifact', a['id']], capture_output=True, text=True,
                timeout=120).stdout)['url']
            body = subprocess.run(['curl', '-fsSL', u], capture_output=True,
                                  text=True, timeout=120).stdout
            d = parse(body)
            if d:
                break
    return d, x['status']


if __name__ == '__main__':
    first = {r['trial']: r['stage'] for r in json.load(open('data/stage_final.json'))}
    second, pending = {}, 0
    for e in json.load(open('data/_stage_nodus_rel_runs.json')):
        d, status = fetch(e['run_id'])
        if d is None:
            pending += 1
            continue
        for r in d:
            if r.get('trial') in first and r.get('stage') in STAGES:
                second[r['trial']] = r['stage']
    pairs = [(first[t], second[t]) for t in second]
    k6, o6 = kappa(pairs, STAGES)
    bin_pairs = [(('none' if a == 'none' else 'aware'),
                  ('none' if b == 'none' else 'aware')) for a, b in pairs]
    k2, o2 = kappa(bin_pairs, ['none', 'aware'])
    print(f'double-coded trials: {len(pairs)}  ({pending} shards still running)')
    print(f'  six-way stage : {o6:.0%} agreement, kappa={k6:.2f}')
    print(f'  aware vs none : {o2:.0%} agreement, kappa={k2:.2f}')
    dis = collections.Counter((a, b) for a, b in pairs if a != b)
    if dis:
        print('  disagreements (first -> second):')
        for (a, b), c in dis.most_common(8):
            print(f'    {a:6} -> {b:6}  x{c}')
    json.dump({'n': len(pairs), 'kappa6': k6, 'agree6': o6,
               'kappa2': k2, 'agree2': o2,
               'second': second}, open('data/stage_reliability.json', 'w'), indent=1)
