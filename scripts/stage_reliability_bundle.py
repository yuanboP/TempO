"""Build bundles for a blind second coding of trials already coded locally.

The F1-F4 taxonomy in the paper reports agreement from an independent
re-coding; the stage analysis needs the same. The first pass was coded by one
model family, so we hand a stratified sample to a different one, with no access
to the first labels, and report Cohen's kappa on the result.

Sample is stratified by task so no single task dominates the statistic.
"""
import json, glob, os, sys, collections
sys.path.insert(0, 'scripts')
from stage_prep import records, stage_of

PER_TASK = 4          # trials per task -> ~50 total
LINE_CAP = 1000
PROTOCOL = open('data/stage_protocol.md').read()

coded = {r['trial']: r for r in json.load(open('data/stage_final.json'))}
# only re-code trials the LOCAL pass produced, so the check is across coders
local = [t for t, r in coded.items() if not r['shard'].startswith('nodus_')]
targets = {r['trial']: r for r in json.load(open('data/stage_coding_targets.json'))}
exc = {json.load(open(f))['trial']: json.load(open(f))
       for f in glob.glob('data/stage_excerpts/*.json')}

by_task = collections.defaultdict(list)
for t in sorted(local):
    by_task[coded[t]['task']].append(t)
sample = []
for task, ts in sorted(by_task.items()):
    sample += ts[:PER_TASK]

os.makedirs('data/stage_bundles_rel', exist_ok=True)
for old in glob.glob('data/stage_bundles_rel/*.md'):
    os.remove(old)

SIZE = 7
made = []
for i in range(0, len(sample), SIZE):
    chunk = sample[i:i + SIZE]
    name = f'rel_{i // SIZE:02d}'
    out = [PROTOCOL, '\n\n---\n\n# Your shard\n',
           'For each trial below: metadata, pre-filtered candidate hits, then '
           'the full agent-authored record stream with item indices and stage '
           'tags. Everything you need is here.\n']
    for t in chunk:
        r = exc[t]
        out.append(f"\n\n## {t}\n")
        out.append(f"task={r['task']}  model={r['model']}  effort={r['effort']}\n")
        out.append(f"n_items={r['n_items']}  first_edit={r['first_edit']}  "
                   f"last_edit={r['last_edit']}\n")
        out.append(f"\n### pre-filtered candidate hits ({r['n_shown']})\n")
        for h in r['hits']:
            out.append(f"- i={h['i']} [{h['stage']}] ({h['kind']}:{h['cue']}) "
                       f"{h['text'][:240]}\n")
        out.append("\n### full record stream\n```\n")
        L = records(targets[t]['log'])
        n, fe, le = len(L), r['first_edit'], r['last_edit']
        for j, l in enumerate(L):
            out.append(f"{j:>4} [{stage_of(j, n, fe, le):5}] {l[:LINE_CAP]}\n")
        out.append("```\n")
    p = f'data/stage_bundles_rel/{name}.md'
    open(p, 'w').write(''.join(out))
    made.append(p)

print(f'{len(sample)} trials sampled from {len(by_task)} tasks -> {len(made)} bundles')
