"""Shard only the trials that have not been coded yet.

Keyed by trial id, so repairing the extractor and regenerating excerpts never
invalidates finished work: a trial already present in data/stage_final.json is
skipped, everything else is redealt into fresh shards.
"""
import json, glob, os

done = set()
if os.path.exists('data/stage_final.json'):
    done = {r['trial'] for r in json.load(open('data/stage_final.json'))}

rows, parked = [], []
for f in sorted(glob.glob('data/stage_excerpts/*.json')):
    d = json.load(open(f))
    if d['trial'] in done:
        continue
    (parked if d['first_edit'] is None else rows).append(d)

SIZE = 7
rows.sort(key=lambda d: (d['task'], d['trial']))
rows = [rows[i] for i in
        sorted(range(len(rows)), key=lambda i: (i % SIZE, i // SIZE))]

out = 'data/stage_shards_todo'
os.makedirs(out, exist_ok=True)
for old in glob.glob(f'{out}/*.json'):
    os.remove(old)
n = 0
for i in range(0, len(rows), SIZE):
    json.dump(rows[i:i + SIZE], open(f'{out}/shard_{n:02d}.json', 'w'), indent=1)
    n += 1
json.dump(parked, open(f'{out}/_no_write_detected.json', 'w'), indent=1)
print(f'{len(done)} already coded; {len(rows)} remaining -> {n} shards; '
      f'{len(parked)} parked without a detected write')
