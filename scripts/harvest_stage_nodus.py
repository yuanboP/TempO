"""Pull finished nodus stage-coding runs into data/stage_coded2/.

Validates each run's final message as a JSON array with the expected keys and
writes it as nodus_<shard>.json; stage_aggregate.py then pools it by trial id
alongside the locally coded shards.
"""
import json, os, re, subprocess, sys

KEYS = {'trial', 'stage'}
VALID = {'plan', 'early', 'mid', 'late', 'final', 'none'}


def get(run_id):
    r = subprocess.run(['nodus', 'runs', 'get', '--run', run_id],
                       capture_output=True, text=True, timeout=120)
    return json.loads(r.stdout)['run']


def parse(text):
    if not text:
        return None
    m = re.search(r'\[\s*\{.*\}\s*\]', text, re.S)   # tolerate stray prose
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except Exception:
        return None
    if not isinstance(d, list) or not d:
        return None
    for r in d:
        if not isinstance(r, dict) or not KEYS <= set(r):
            return None
        if r['stage'] not in VALID:
            return None
    return d


if __name__ == '__main__':
    runs = json.load(open('data/_stage_nodus_runs.json'))
    done = pending = bad = 0
    cost = 0.0
    for e in runs:
        if 'run_id' not in e:
            bad += 1
            continue
        out = f"data/stage_coded2/nodus_{e['shard'].replace('shard_','')}.json"
        if os.path.exists(out):
            done += 1
            continue
        x = get(e['run_id'])
        cost += (x.get('usage') or {}).get('estimatedCostUsd') or 0
        if x['status'] in ('queued', 'running'):
            pending += 1
            continue
        d = parse(str(x.get('finalOutput') or ''))
        if d is None:
            # Agents often write the deliverable to a run artifact and leave
            # only a status line as the final message. The JSON is there.
            for a in (x.get('artifacts') or []):
                if a.get('status') != 'available':
                    continue
                u = subprocess.run(['nodus', 'runs', 'artifact', '--run',
                                    e['run_id'], '--artifact', a['id']],
                                   capture_output=True, text=True, timeout=120)
                try:
                    url = json.loads(u.stdout)['url']
                except Exception:
                    continue
                body = subprocess.run(['curl', '-fsSL', url],
                                      capture_output=True, text=True, timeout=120).stdout
                d = parse(body)
                if d is not None:
                    print(f"    (recovered {e['shard']} from artifact {a['path']})")
                    break
        if d is None:
            print(f"  !! {e['shard']}: {x['status']}, unusable output "
                  f"{str(x.get('error'))[:80]}")
            bad += 1
            continue
        json.dump(d, open(out, 'w'), indent=1)
        done += 1
        print(f"  {e['shard']}: {len(d)} trials -> {out}")
    print(f'\nharvested {done}, still running {pending}, failed {bad} '
          f'| spend so far ${cost:.2f}')
