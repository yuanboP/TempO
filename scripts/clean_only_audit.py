"""What does the scoreboard look like if contaminated runs are dropped outright?

A cell can be fed by two jobs: an original run and a later rerun with the
scaffold's search tool switched off. Keeping both and merging them is what
produced the unequal-opportunity objection, so this asks the other question --
score every cell from its search-disabled job alone, and report what that costs
in coverage.

Clean means the job spec disables search: Codex jobs carry web_search=disabled,
Claude jobs carry disallowed_tools=WebSearch,WebFetch. A job with neither is
dirty; a job with no spec at all is unknown and treated as dirty, because the
whole point is to stop assuming.

Run: python3 scripts/clean_only_audit.py
"""
import glob, json, os, sys

sys.path.insert(0, 'scripts')
_ns = {}
exec(open('scripts/pool24_map.py').read().split('def cell_scores')[0], _ns)
WAVE1, WAVE2, scan, tasks = _ns['WAVE1'], _ns['WAVE2'], _ns['scan'], _ns['tasks']


def clean_jobs():
    """job name -> True if that job ran with search disabled."""
    out = {}
    for f in glob.glob('jobs/*.json'):
        try:
            d = json.load(open(f))
        except Exception:
            continue
        name = d.get('job_name')
        if not name:
            continue
        for a in d.get('agents', []):
            kw = a.get('kwargs') or {}
            ok = (kw.get('web_search') == 'disabled'
                  or 'WebSearch' in str(kw.get('disallowed_tools', '')))
            out[name] = out.get(name, False) or ok
    return out


CLEAN = clean_jobs()
_, W1, W2 = tasks()
cells = sorted(set(WAVE1) | set(WAVE2))

print(f'{"cell":34}{"w1 all":>7}{"w1 cln":>7}{"w2 all":>7}{"w2 cln":>7}   dropped jobs')
rows, lost = {}, []
for c in cells:
    w1j, w2j = WAVE1.get(c, []), WAVE2.get(c, [])
    w1c = [j for j in w1j if CLEAN.get(j)]
    w2c = [j for j in w2j if CLEAN.get(j)]
    a1, k1 = scan(w1j, W1), scan(w1c, W1)
    a2, k2 = scan(w2j, W2), scan(w2c, W2)
    drop = [j for j in w1j + w2j if not CLEAN.get(j)]
    print(f'{c[0]+" "+c[1]:34}{len(a1):>7}{len(k1):>7}{len(a2):>7}{len(k2):>7}   {",".join(drop) or "-"}')
    merged = {**k1, **k2}
    rows[c] = merged
    if not merged:
        lost.append(c)

print('\n--- clean-only scoreboard ---')
tot = {'P': 0, 'R': 0, 'C': 0}
for c, m in sorted(rows.items()):
    if not m:
        continue
    v = [x[0] for x in m.values()]
    P, R, C = v.count('P'), v.count('R'), v.count('C')
    for k, n in (('P', P), ('R', R), ('C', C)):
        tot[k] += n
    rot = R / (P + R) if P + R else float('nan')
    print(f'{c[0]+" "+c[1]:34} n={len(v):3} P={P:3} R={R:3} C={C:3} rot={rot:.0%}')
print(f"\ntotal cells={sum(tot.values())} P={tot['P']} R={tot['R']} C={tot['C']} "
      f"pooled rot={tot['R']/(tot['P']+tot['R']):.1%}")
if lost:
    print('\nCELLS WITH NO CLEAN RUN AT ALL:')
    for c in lost:
        print('  ', c)
