"""Count trials in which the AGENT reached the network for upstream source.

Naive line-grep over the raw log massively overcounts: the workspace is itself
a clone of the upstream repository, so `git remote -v`, package manifests,
READMEs and tool results all contain the project's GitHub URL. This scans only
agent-authored tool CALLS (reusing stage_prep's format-aware record reader) and
requires an actual fetch verb, then separates:

  fetch_any      the agent ran curl/wget/git-clone/pip-download against a URL
  fetch_upstream that URL names the upstream project this task was mined from
  web_search     the agent invoked a search tool the scaffold did not block

Output: data/network_audit.json
"""
import json, re, collections, sys
sys.path.insert(0, 'scripts')
from stage_prep import records

UPSTREAM = {
    'celery-gevent-terminate': 'celery', 'cement-file-log': 'cement',
    'cement-generate-vars': 'cement', 'composer-search': 'composer',
    'crystal-pg-codec-lookup': r'crystal|graphile', 'ibis-pyarrow-dataset': 'ibis',
    'jinja-title-brackets': 'jinja', 'lodash-by-iteratee': 'lodash',
    'redis-client-unblock': 'redis', 'shapely-split-endpoint': 'shapely',
    'sphinx-type-alias-xref': 'sphinx', 'svelte-style-directives': 'svelte',
    'vue-stable-scoped-slots': 'vue',
}
# an actual retrieval the agent initiated, not a URL sitting in a file
FETCH = re.compile(r'\b(?:curl|wget)\b[^\n]{0,200}?https?://|'
                   r'\bgit\s+clone\b[^\n]{0,200}?https?://|'
                   r'\bgit\s+fetch\b[^\n]{0,120}?https?://|'
                   r'\bpip\s+download\b|\bnpm\s+pack\b', re.I)
SEARCH = re.compile(r'web_search|web__run|browser\.search|WebFetch|WebSearch', re.I)
# ordinary environment setup, not fix retrieval
INSTALL = re.compile(r'pip\s+install|npm\s+(?:i|install|ci)\b|yarn\s+add|'
                     r'composer\s+(?:require|install)|apt-get\s+install|'
                     r'uv\s+(?:pip\s+)?install', re.I)

rows = json.load(open('data/stage_coding_targets.json'))
out, tally = {}, collections.Counter()
per_task = collections.defaultdict(lambda: [0, 0, 0])
for r in rows:
    try:
        L = records(r['log'])
    except Exception:
        continue
    key = next((k for k in UPSTREAM if k in r['task']), None)
    up = re.compile(UPSTREAM[key], re.I) if key else None
    fetch, upstream, search = [], [], []
    for l in L:
        if not l.startswith('<<TOOL>>'):
            continue                      # agent-issued calls only
        if SEARCH.search(l):
            search.append(l[:220])
        if INSTALL.search(l):
            continue
        m = FETCH.search(l)
        if m:
            fetch.append(l[:220])
            seg = l[m.start():m.start() + 260]
            if up and up.search(seg):
                upstream.append(seg)
    per_task[r['task']][2] += 1
    if fetch or search:
        tally['any'] += 1
        if fetch:
            tally['fetch'] += 1
            per_task[r['task']][0] += 1
        if upstream:
            tally['upstream'] += 1
            per_task[r['task']][1] += 1
        if search:
            tally['search'] += 1
        out[r['trial']] = {'task': r['task'], 'model': r['model'],
                           'n_fetch': len(fetch), 'n_upstream': len(upstream),
                           'n_search': len(search),
                           'sample': (upstream or fetch or search)[:3]}

json.dump(out, open('data/network_audit.json', 'w'), indent=1)
n = len(rows)
print(f'trajectories scanned: {n}  (agent-issued tool calls only)')
for k, lab in [('any', 'network activity of any kind'),
               ('fetch', 'ran curl/wget/git-clone on a URL'),
               ('upstream', '  ...naming this task\'s upstream project'),
               ('search', 'invoked a web-search tool')]:
    print(f'  {lab:38} {tally[k]:4} ({tally[k]/n:5.1%})')
print('\nby task (fetched-upstream / any-fetch / trials):')
for t, (f, u, b) in sorted(per_task.items(), key=lambda kv: -kv[1][1]):
    if f or u:
        print(f'  {t:28} {u:3} / {f:3} / {b:3}')
