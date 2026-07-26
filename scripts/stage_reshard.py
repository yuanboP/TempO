"""Rebuild the coding shards from data/stage_excerpts.

One trial per row, no duplicates, and trials whose write detection failed are
parked in an `undated` list rather than shipped with unusable stage tags.
"""
import json, glob, os

SIZE = 7
rows = []
undated = []
for f in sorted(glob.glob('data/stage_excerpts/*.json')):
    d = json.load(open(f))
    (undated if d['first_edit'] is None else rows).append(d)

# stable order, and spread each task across shards so no coder sees one task
rows.sort(key=lambda d: (d['task'], d['trial']))
rows = [rows[i] for i in
        sorted(range(len(rows)), key=lambda i: (i % SIZE, i // SIZE))]

os.makedirs('data/stage_shards2', exist_ok=True)
for old in glob.glob('data/stage_shards2/*.json'):
    os.remove(old)
n = 0
for i in range(0, len(rows), SIZE):
    json.dump(rows[i:i + SIZE],
              open(f'data/stage_shards2/shard_{n:02d}.json', 'w'), indent=1)
    n += 1
json.dump(undated, open('data/stage_shards2/_no_write_detected.json', 'w'), indent=1)

seen = {r['trial'] for r in rows}
assert len(seen) == len(rows), 'duplicate trial in shards'
sizes = [os.path.getsize(p) for p in glob.glob('data/stage_shards2/shard_*.json')]
print(f'{len(rows)} codeable trials -> {n} shards of {SIZE} '
      f'(max {max(sizes)//1024}KB); {len(undated)} parked without a write')
