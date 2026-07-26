"""Pool the coded shards, keyed by trial id rather than by shard index.

Coders record the index of the deciding record (`item`), so the stage can be
recomputed against the current write boundaries without re-reading any log.
That matters: the write detector was repaired several times mid-pass, and a
label of "plan" computed against a bad first_edit is not the same claim as
"plan" computed against a good one. Trials whose stage moves are reported, not
silently rewritten.

Output: data/stage_final.json
"""
import json, glob, os, collections

exc = {}
for f in glob.glob('data/stage_excerpts/*.json'):
    d = json.load(open(f))
    exc[d['trial']] = d

def stage_of(i, n, fe, le):
    if fe is None:
        return 'plan' if i < n * 0.5 else 'final'
    if i < fe:  return 'plan'
    if i > le:  return 'final'
    f = (i - fe) / max(1, le - fe)
    return 'early' if f < 1 / 3 else ('mid' if f < 2 / 3 else 'late')

rows, dup, moved, nofe = {}, collections.defaultdict(list), [], 0
for f in sorted(glob.glob('data/stage_coded2/*.json')):
    try:
        recs = json.load(open(f))
    except Exception as e:
        print(f'  !! unreadable {f}: {e}')
        continue
    for r in recs:
        t = r.get('trial')
        if t not in exc:
            continue
        d = exc[t]
        item = r.get('item', -1)
        stated = r.get('stage')
        if stated == 'none' or item is None or item < 0:
            final = 'none' if stated == 'none' else stated
        else:
            final = stage_of(item, d['n_items'], d['first_edit'], d['last_edit'])
            if final != stated:
                moved.append((t, stated, final, item, d['first_edit'], d['last_edit']))
        if d['first_edit'] is None:
            nofe += 1
        rec = {'trial': t, 'task': d['task'], 'model': d['model'],
               'effort': d['effort'], 'stage': final, 'stage_as_coded': stated,
               'channel': r.get('channel', 'none'), 'item': item,
               'confidence': r.get('confidence', 'low'),
               'evidence': r.get('evidence', ''), 'shard': os.path.basename(f)}
        if t in rows:
            dup[t].append(rec)
        else:
            rows[t] = rec

json.dump(list(rows.values()), open('data/stage_final.json', 'w'), indent=1)

c = collections.Counter(r['stage'] for r in rows.values())
n = len(rows)
print(f'coded trials pooled: {n}  (of {len(exc)} with excerpts)')
print('stage distribution:')
for s in ('plan', 'early', 'mid', 'late', 'final', 'none'):
    print(f'  {s:6} {c[s]:4}  {c[s]/n:5.1%}')
aware = n - c['none']
print(f'\nany visible awareness: {aware}/{n} = {aware/n:.0%}')
if aware:
    print(f'  of those, before the first write: {c["plan"]}/{aware} = {c["plan"]/aware:.0%}')
print(f'\nstages recomputed away from the coder\'s label: {len(moved)}')
for m in moved[:12]:
    print(f'  {m[0][:44]:44} {m[1]:5} -> {m[2]:5} (item {m[3]}, span {m[4]}..{m[5]})')
print(f'\ntrials double-coded across shards: {len(dup)}')
ch = collections.Counter(r['channel'] for r in rows.values() if r['stage'] != 'none')
print('channel of first awareness:', dict(ch))
