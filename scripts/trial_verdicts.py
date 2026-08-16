"""Resolve one verdict per trial id, using the same epoch discipline as
per_task_headline.py: the re-adjudicated verdict when the trial was regraded,
otherwise the trial's own verdict but only if it was graded after the oracle
repair boundary. Trials that satisfy neither are left out rather than guessed.
Trials exposed to scaffold-provided server search are also left out, matching
the paper's eligibility rule.

Output: data/trial_verdicts.json  {trial_id: "P"|"R"|"C"}
"""
import json, glob, os, re, datetime

EPOCH = datetime.datetime(2026, 7, 24, 21, 17).timestamp()
UNMODIFIED = {'vue-stable-scoped-slots'}
PAT = re.compile(r'"verdict":\s*"(PASS[^"]*|FAIL[^"]*)"'
                 r'|VERDICT:?\s+(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))'
                 r'|^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))', re.M)
SEARCH_EXPOSED = {
    os.path.basename(row["trial"])
    for row in json.load(open("data/excluded_runs.json"))["search_tool_trials"]
}

def rv(td):
    p = td + '/verifier/test-stdout.txt'
    if not os.path.exists(p):
        return None
    ms = PAT.findall(open(p, errors='replace').read())
    if not ms:
        return None
    a, b, c = ms[-1]
    return a or b or c

maps = {}
for f in ['data/_regrade_batch_map.json', 'data/_regrade_cr_map.json',
          'data/_crystal_regrade_map.json', 'data/_regrade_o1_map.json']:
    if os.path.exists(f):
        maps.update(json.load(open(f)))
micro = {}
for jd in ['regrade-batch2', 'regrade-batch3', 'regrade-cr', 'crystal-regrade',
           'regrade-o1', 'regrade-o1b', 'regrade-o1c']:
    for td in glob.glob(f'jobs/{jd}/perfprep-*__*'):
        v = rv(td)
        if v:
            micro[os.path.basename(td).split('__')[0]] = v
repaired = {}
for m, o in maps.items():
    if not isinstance(o, str):
        continue
    if m.startswith('NOCHANGE'):
        repaired[m.split('::', 2)[2]] = 'FAIL(correctness)'
    elif o.startswith('jobs/') and m in micro:
        repaired[o] = micro[m]

def trial_dir(log):
    """jobs/<job>/<trial> from any log path.

    Claude logs sit at <trial>/agent/claude-code.txt, but codex rollouts sit at
    <trial>/agent/sessions/YYYY/MM/DD/rollout-*.jsonl. Walking up two levels
    resolves the codex ones to .../sessions/2026/07 and silently drops the
    verdict, which threw away 240 of 357 trials and left an analysis that was
    accidentally GPT-only.
    """
    parts = log.split(os.sep)
    if 'jobs' in parts:
        i = parts.index('jobs')
        if len(parts) > i + 2:
            return os.sep.join(parts[:i + 3])
    return os.path.dirname(os.path.dirname(log))

out, missing, excluded = {}, 0, 0
for r in json.load(open('data/stage_coding_targets.json')):
    if r["trial"] in SEARCH_EXPOSED:
        excluded += 1
        continue
    td = trial_dir(r['log'])
    v = repaired.get(td)
    if v is None:
        vp = td + '/verifier/test-stdout.txt'
        if r['task'] in UNMODIFIED or (os.path.exists(vp)
                                       and os.path.getmtime(vp) > EPOCH):
            v = rv(td)
    if v:
        out[r['trial']] = 'P' if v.startswith('PASS') else (
            'R' if 'regress' in v else 'C')
    else:
        missing += 1

json.dump(out, open('data/trial_verdicts.json', 'w'), indent=1)
import collections
c = collections.Counter(out.values())
print(f'resolved {len(out)} trials  P={c["P"]} R={c["R"]} C={c["C"]}  '
      f'| {excluded} search-exposed excluded | '
      f'{missing} left unresolved (pre-boundary, never regraded)')
