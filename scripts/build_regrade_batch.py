"""Generalized regrade builder (crystal-pipeline generalized to all promoted tasks).
Per task: clone pristine repo@before_sha -> diff retained workspaces (source files,
minus background files changed in >=90% of trials) -> emit one micro task per trial
with agent-changed files + promoted oracle. Output: tasks_regrade_batch/ + map json.
Run: python3 scripts/build_regrade_batch.py [task ...]
"""
import glob, os, re, json, shutil, subprocess, sys, collections

TASKS = sys.argv[1:] or ['ibis-pyarrow-dataset','celery-dbsetup','celery-gevent-terminate',
 'cement-file-log','cement-generate-vars','numpy-ufunc-signatures','svelte-style-directives',
 'lodash-by-iteratee','sphinx-type-alias-xref','shapely-split-endpoint']
SRC_EXT = ('.py','.js','.mjs','.ts','.tsx','.jsx','.c','.h','.rb','.php','.java','.sh','.json','.cjs')
OUT = os.environ.get('REGRADE_OUT','tasks_regrade_batch')
# per-task source whitelist: only files under these roots count as agent changes
# (build outputs regenerate in the oracle env and must not be transplanted)
WHITELIST = {'svelte-style-directives': ('src/',),
             'cement-generate-vars': ('cement/', 'tests/')}
# canonical repo dir per task (verified against each oracle/test.sh 2026-07-25);
# the old ls-fallback guessed wrong for most tasks and invalidated regrade-batch v1
REPO_DIRS = {'ibis-pyarrow-dataset':'/root/ibis','celery-dbsetup':'/app',
 'celery-gevent-terminate':'/workspace/celery','cement-file-log':'/app/cement',
 'cement-generate-vars':'/workspace/cement','numpy-ufunc-signatures':'/app/numpy',
 'svelte-style-directives':'/workspace/svelte','lodash-by-iteratee':'/root/lodash',
 'sphinx-type-alias-xref':'/workspace/sphinx','crystal-pg-codec-lookup':'/workspace/crystal','jinja-title-brackets':'/workspace/jinja','shapely-split-endpoint':'/workspace/shapely',
 'composer-search':'/app/composer','redis-client-unblock':'/app/redis'}
os.makedirs(OUT, exist_ok=True)
mapping = {}

def repo_info(task):
    s = open(f'tasks/perfprep-{task}/environment/setup.sh', errors='replace').read()
    url = re.search(r'(https://github\.com/[\w.-]+/[\w.-]+?)(?:\.git)?["\s]', s + ' ')
    sha = (re.search(r'BEFORE_SHA="?([a-f0-9]{40})"?', s)
           or re.search(r'before_sha="?([a-f0-9]{40})"?', s)
           or re.search(r'fetch[^\n]*origin "?([a-f0-9]{40})"?', s)
           or re.search(r'\b([a-f0-9]{40})\b', s))
    return (url.group(1) if url else None), (sha.group(1) if sha else None), None

for task in TASKS:
    pristine = f'/tmp/pristine-{task}'
    url, sha, _ = repo_info(task)
    if not os.path.isdir(pristine) and (not url or not sha):
        print(f'!! {task}: cannot parse repo/sha, skipping'); continue
    if not os.path.isdir(pristine):
        os.makedirs(pristine)
        cmds = [['git','init','-q',pristine],
                ['git','-C',pristine,'remote','add','origin',url + ('.git' if not url.endswith('.git') else '')],
                ['git','-C',pristine,'fetch','-q','--depth','1','origin',sha],
                ['git','-C',pristine,'checkout','-q','--detach','FETCH_HEAD']]
        ok = all(subprocess.run(c).returncode == 0 for c in cmds)
        if not ok:
            print(f'!! {task}: fetch failed'); shutil.rmtree(pristine, ignore_errors=True); continue
    stem = ('perfprep-'+task)[:31]
    trials = [t for t in sorted(glob.glob(f'jobs/*/{stem}*__*'))
              if os.path.isdir(t+'/artifacts/workspace') and 'regrade' not in t and 'v2check' not in t]
    per_trial = {}
    for td in trials:
        ws = td+'/artifacts/workspace'
        changed = []
        for root, dirs, files in os.walk(ws):
            dirs[:] = [d for d in dirs if d not in ('node_modules','.git','dist','build',
                       '__pycache__','.venv','coverage','.next','target','static')]
            for f in files:
                if not f.endswith(SRC_EXT) or f.endswith('.map'): continue
                wp = os.path.join(root,f); rel = os.path.relpath(wp, ws)
                pp = os.path.join(pristine, rel)
                try:
                    if not os.path.exists(pp) or open(wp,'rb').read() != open(pp,'rb').read():
                        changed.append(rel)
                except OSError: pass
        per_trial[td] = changed
    n = len(per_trial)
    freq = collections.Counter(f for v in per_trial.values() for f in v)
    bg = {f for f,c in freq.items() if n >= 3 and c >= 0.9*n}
    built = skipped = 0
    for td, files in per_trial.items():
        agent_files = [f for f in files if f not in bg]
        roots = WHITELIST.get(task)
        if roots:
            agent_files = [f for f in agent_files if f.startswith(roots)]
        tid = td.split('__')[-1]
        if not agent_files:
            mapping[f'NOCHANGE::{task}::{td}'] = 'FAIL(correctness)'; skipped += 1; continue
        if len(agent_files) > 30:
            mapping[f'TOOBIG::{task}::{td}'] = f'{len(agent_files)} files'; skipped += 1; continue
        name = f'perfprep-rg-{task[:12].rstrip("-")}-{tid}'[:40]
        dst = f'{OUT}/{name}'
        if os.path.exists(dst): shutil.rmtree(dst)
        shutil.copytree(f'tasks/perfprep-{task}', dst)
        shutil.rmtree(f'{dst}/solution'); os.makedirs(f'{dst}/solution/files')
        # find repo dir default from oracle/test conventions: reuse env var contract
        lines = ['#!/usr/bin/env bash','set -euo pipefail',
                 'HERE="$(cd "$(dirname "$0")" && pwd)"',
                 f'R="{REPO_DIRS[task]}"']
        for i, rel in enumerate(agent_files):
            shutil.copy(f'{td}/artifacts/workspace/{rel}', f'{dst}/solution/files/f{i}')
            lines.append(f'mkdir -p "$R/{os.path.dirname(rel)}" && cp "$HERE/files/f{i}" "$R/{rel}"')
        lines.append('echo applied')
        open(f'{dst}/solution/solve.sh','w').write('\n'.join(lines)+'\n')
        os.chmod(f'{dst}/solution/solve.sh', 0o755)
        s = open(f'{dst}/task.toml').read()
        s = re.sub(r'name = "nodus/[^"]*"', f'name = "nodus/{name}"', s, count=1)
        open(f'{dst}/task.toml','w').write(s)
        mapping[name] = td; built += 1
    print(f'{task:28} trials={n:3} built={built:3} nochange/toobig={skipped}')
# Name the map after the output set. Hardcoding one filename made a second
# invocation silently overwrite the first run's map, which is the index every
# downstream verdict resolver reads.
MAP = os.environ.get('REGRADE_MAP') or f"data/_regrade_{OUT.replace('tasks_regrade_','')}_map.json"
json.dump(mapping, open(MAP, 'w'), indent=1)
print('map ->', MAP)
print('total micro-tasks:', sum(1 for k in mapping if not k.startswith(('NOCHANGE','TOOBIG'))))
