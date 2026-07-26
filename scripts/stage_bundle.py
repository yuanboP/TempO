"""Build one self-contained bundle per remaining shard, for nodus coders.

Nodus agents run in a remote sandbox and cannot see the 284MB of local
trajectories. Every local coder said the excerpt alone was not enough and went
to the raw log, so shipping only the excerpt would systematically produce
`none` labels. Instead we ship the same record stream the excerpt is derived
from: agent-authored records only, one per line, prefixed with the item index
and the stage it falls in. That is what a coder actually reads, and it is two
orders of magnitude smaller than the log.

Output: data/stage_bundles/shard_NN.md  (protocol + excerpt + full record stream)
"""
import json, glob, os, sys
sys.path.insert(0, 'scripts')
from stage_prep import records, stage_of

LINE_CAP = 1000        # per record; enough for a patch hunk's opening lines
PROTOCOL = open('data/stage_protocol.md').read()
targets = {r['trial']: r for r in json.load(open('data/stage_coding_targets.json'))}

os.makedirs('data/stage_bundles', exist_ok=True)
for old in glob.glob('data/stage_bundles/*.md'):
    os.remove(old)

made = []
for f in sorted(glob.glob('data/stage_shards_todo/shard_*.json')):
    name = os.path.basename(f).replace('.json', '')
    rows = json.load(open(f))
    out = [PROTOCOL, '\n\n---\n\n# Your shard\n',
           'Below, for each trial: its metadata, the pre-filtered candidate '
           'hits, and then the FULL agent-authored record stream with item '
           'indices and stage tags. You do not need any other file — the '
           'record stream is what you would have read in the raw log.\n']
    for r in rows:
        t = r['trial']
        out.append(f"\n\n## {t}\n")
        out.append(f"task={r['task']}  model={r['model']}  effort={r['effort']}\n")
        out.append(f"n_items={r['n_items']}  first_edit={r['first_edit']}  "
                   f"last_edit={r['last_edit']}\n")
        out.append(f"\n### pre-filtered candidate hits ({r['n_shown']})\n")
        for h in r['hits']:
            out.append(f"- i={h['i']} [{h['stage']}] ({h['kind']}:{h['cue']}) "
                       f"{h['text'][:240]}\n")
        out.append(f"\n### full record stream\n```\n")
        try:
            L = records(targets[t]['log'])
        except Exception as e:
            out.append(f"<<unavailable: {e}>>\n")
            L = []
        n, fe, le = len(L), r['first_edit'], r['last_edit']
        for i, l in enumerate(L):
            out.append(f"{i:>4} [{stage_of(i, n, fe, le):5}] {l[:LINE_CAP]}\n")
        out.append("```\n")
    p = f'data/stage_bundles/{name}.md'
    open(p, 'w').write(''.join(out))
    made.append((p, os.path.getsize(p)))

tot = sum(s for _, s in made)
print(f'{len(made)} bundles, total {tot/1e6:.1f} MB, '
      f'median {sorted(s for _, s in made)[len(made)//2]/1024:.0f} KB, '
      f'max {max(s for _, s in made)/1024:.0f} KB')
