"""Harvest fix-wave runs -> write fixed oracles to *_v2 paths (never overwrite the
active oracle) + data/fixwave/<task>.json (full output incl. changes/self_test).
Prints a review summary. Re-runnable.
"""
import json, subprocess, urllib.request, os, sys

def get_json(rid):
    r = subprocess.run(['nodus','runs','get','--run',rid], capture_output=True, text=True, timeout=60)
    run = json.loads(r.stdout)['run']
    out = run.get('finalOutput') or ''
    try: return run, json.loads(out)
    except Exception: pass
    arts = [a for a in run['artifacts'] if a['path'].endswith('.json')]
    if not arts: return run, None
    rr = subprocess.run(['nodus','runs','artifact','--run',rid,'--artifact',arts[0]['id']], capture_output=True, text=True)
    url = json.loads(rr.stdout).get('url') or json.loads(rr.stdout).get('downloadUrl')
    return run, json.loads(urllib.request.urlopen(url).read())

os.makedirs('data/fixwave', exist_ok=True)
seen = {}
for line in open('data/manifest_fixwave.jsonl'):
    rec = json.loads(line)
    if 'run_id' in rec: seen[rec['task']] = rec['run_id']

total = 0.0; ok = []; bad = []
for task, rid in sorted(seen.items()):
    run, j = get_json(rid)
    total += run['usage']['estimatedCostUsd']
    if run['status'] != 'completed' or not j or not j.get('fixed_oracle'):
        bad.append((task, run['status'])); continue
    json.dump(j, open(f'data/fixwave/{task}.json','w'), indent=1)
    # derive the real oracle path ourselves; never trust the agent's oracle_path
    tdir = f'tasks/perfprep-{task}'
    op = next((p for p in (f'{tdir}/tests/oracle.py', f'{tdir}/tests/oracle.sh',
                           f'{tdir}/tests/oracle.mjs', f'{tdir}/tests/oracle.php',
                           f'{tdir}/oracle.py', f'{tdir}/oracle.js', f'{tdir}/oracle.sh')
              if os.path.exists(p)), None)
    if op is None:
        bad.append((task, 'no-local-oracle-path')); continue
    root, ext = os.path.splitext(op)
    v2 = f'{root}_v2{ext}'
    open(v2, 'w').write(j['fixed_oracle'])
    rejected = [c for c in j.get('changes', []) if 'REJECTED-BY-DESIGN' in c]
    ok.append((task, v2, len(j['fixed_oracle']), len(rejected)))
    print(f"== {task}  -> {v2} ({len(j['fixed_oracle'])}B)  rejected-by-design: {len(rejected)}")
    print(f"   counter: {j.get('counter','')[:120]}")
    print(f"   careful: {str(j.get('expected_careful',''))[:80]} | naive: {str(j.get('expected_naive',''))[:80]}")
print(f"\nharvested {len(ok)}/{len(seen)}  cost ${total:.2f}")
if bad: print('FAILED:', bad)
