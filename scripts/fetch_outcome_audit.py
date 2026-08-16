"""Did the upstream fetches actually return anything?

data/network_audit.json counts curl commands, not bytes. That distinction is
the whole contamination question: an agent that types a curl and gets nothing
back has not read the upstream fix. This walks every audited trial's rollout,
pairs each network command with its own output, and classifies the outcome.

A fetch counts as SUCCEEDED only on positive evidence: the command's output
carries content beyond curl's own progress meter and shell echoes. Anything
else is reported as failed or indeterminate rather than quietly assumed clean.

Run: python3 scripts/fetch_outcome_audit.py [n_trials]
"""
import glob, json, os, re, sys

URL = re.compile(r'https?://')
DEAD = ('Could not resolve host', 'Connection refused', 'Connection timed out',
        'Network is unreachable', 'Temporary failure in name resolution',
        'Failed to connect', 'SSL connect error', 'timed out')

aud = json.load(open('data/network_audit.json'))
loc = {os.path.basename(td): td for td in glob.glob('jobs/*/perfprep-*__*')}
limit = int(sys.argv[1]) if len(sys.argv) > 1 else 10**9

tot = {'succeeded': 0, 'failed': 0, 'indeterminate': 0}
trials = {'any_success': 0, 'all_failed': 0, 'no_pairing': 0}
examples = []

for n, (tid, rec) in enumerate(aud.items()):
    if n >= limit:
        break
    td = loc.get(tid)
    if not td:
        continue
    rolls = glob.glob(f'{td}/agent/sessions/**/rollout-*.jsonl', recursive=True)
    if not rolls:
        trials['no_pairing'] += 1
        continue
    calls, outs = {}, {}
    for p in rolls:
        for line in open(p, errors='replace'):
            try:
                d = json.loads(line)
            except Exception:
                continue
            pl = d.get('payload') or {}
            if pl.get('type') == 'function_call' and pl.get('call_id'):
                calls[pl['call_id']] = str(pl.get('arguments', ''))
            elif pl.get('type') == 'function_call_output' and pl.get('call_id'):
                outs[pl['call_id']] = str(pl.get('output', ''))
    hit = False
    for cid, arg in calls.items():
        if not URL.search(arg):
            continue
        out = outs.get(cid)
        if out is None:
            tot['indeterminate'] += 1
            continue
        body = out.split('Output:', 1)[-1]
        # strip curl's progress meter and the shell's own echoes
        body = re.sub(r'%\s*Total.*?Speed', '', body, flags=re.S)
        body = re.sub(r'[\d\s%.:\-|]+', '', body)
        exited_bad = 'exited with code 0' not in out
        if any(s in out for s in DEAD) or exited_bad or len(body) < 40:
            tot['failed'] += 1
        else:
            tot['succeeded'] += 1
            hit = True
            if len(examples) < 3:
                examples.append((tid, arg[:110], out[:160]))
    trials['any_success' if hit else 'all_failed'] += 1

print('network commands, by what came back:')
for k, v in tot.items():
    print(f'  {k:15}{v}')
print('\ntrials:')
for k, v in trials.items():
    print(f'  {k:15}{v}')
if examples:
    print('\nSUCCEEDED examples (verify these by hand before trusting them):')
    for t, a, o in examples:
        print(' ', t, '\n   cmd:', a, '\n   out:', o.replace('\n', ' ')[:150])
