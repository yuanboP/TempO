"""The full model x reasoning-tier x task matrix, from each trial's own config.

Every trial records its own `agent.kwargs.reasoning_effort` in config.json, so
the tier does not have to be guessed from the job name -- which matters because
the r3 "matrix" jobs run three tiers under one job name, and job-name parsing
silently collapses them.

Reports, per model-tier, the verdict on each of the 15 admitted tasks and which
cells were never run.
"""
import glob, json, os, re, collections, sys

PAT = re.compile(r'"verdict":\s*"(PASS[^"]*|FAIL[^"]*)"'
                 r'|VERDICT:?\s+(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))',
                 re.M)
BAD_JOBS = ('deadkey',)          # dead API key: empty runs that read as failures
TIERS = ['medium', 'high', 'xhigh', 'ultra', 'max', 'default']
NAME = {'gpt-5.6-sol': 'GPT-5.6 Sol', 'gpt-5.6-terra': 'GPT-5.6 Terra',
        'gpt-5.6-luna': 'GPT-5.6 Luna', 'claude-fable-5': 'Claude Fable 5',
        'claude-opus-5': 'Claude Opus 5', 'claude-opus-4-8': 'Claude Opus 4.8',
        'claude-sonnet-5': 'Claude Sonnet 5', 'grok-4.5': 'Grok-4.5'}


# Re-adjudicated tasks (crystal, redis, shapely, ...) do not carry a parseable
# verdict in their own test-stdout.txt; theirs live in the regrade map. Reading
# the raw file alone silently drops every trial of those tasks, which made three
# tasks look as though they had never been run.
_ns = {}
exec(open('scripts/per_task_headline.py').read().split('per = collections')[0], _ns)
_rv, _repaired, _EPOCH = _ns['rv'], _ns['repaired'], _ns['EPOCH']
# The hand-kept exemption list held one task (vue). Derive it instead: a task
# whose tests/ carries no promoted *_v2.* and no *.bak* was never touched by the
# repair, so its pre-boundary verdicts are adjudicated by the oracle still in
# use. This recovers caddy/koa, whose oracles were built after the audit and
# never needed repairing, without weakening the rule for anything that was.
sys.path.insert(0, 'scripts')
from oracle_unmodified import unmodified as _unmod_fn
_UNMOD = {t for t in (os.path.basename(d).replace('perfprep-', '')
                      for d in glob.glob('tasks/perfprep-*'))
          if _unmod_fn('tasks/perfprep-' + t)}


def verdict(td, task=None):
    v = _repaired.get(td)
    if v is None:
        vp = td + '/verifier/test-stdout.txt'
        exempt = task in _UNMOD or f'{task}-r3' in _UNMOD
        if exempt or (os.path.exists(vp) and os.path.getmtime(vp) > _EPOCH):
            v = _rv(td)
    if not v:
        return None
    return 'P' if v.startswith('PASS') else ('R' if 'regress' in v else 'C')


def load_tasks():
    ns = {}
    exec(open('scripts/per_task_headline.py').read().split('per = collections')[0], ns)
    return ns['TIER13'] + ['caddy-prefer-wildcard', 'koa-ipv6-url']


def canon(stem, tasks):
    stem = re.sub(r'-r3$|-r$', '', stem.replace('perfprep-', ''))
    return next((t for t in tasks if t.startswith(stem) or stem.startswith(t)), None)


# The paper's pool: the scoring sweep, never the ablation arms. The r3 jobs are
# added because they are the only place caddy/koa were run.
SCORING = set(_ns['SCORING']) | {j for j in os.listdir('jobs')
                                 if '-r3' in j or j.startswith('r3-')}


def build(tasks, restrict=True):
    cell = collections.defaultdict(collections.Counter)   # (model,tier,task)->counts
    for td in glob.glob('jobs/*/perfprep-*__*'):
        if any(b in td for b in BAD_JOBS):
            continue
        if restrict and td.split('/')[1] not in SCORING:
            continue
        cfg = td + '/config.json'
        if not os.path.exists(cfg):
            continue
        try:
            c = json.load(open(cfg))
        except Exception:
            continue
        ag = c.get('agent') or {}
        model = NAME.get(ag.get('model_name'))
        tier = (ag.get('kwargs') or {}).get('reasoning_effort') or 'default'
        task = canon(os.path.basename(td).split('__')[0], tasks)
        if not (model and task):
            continue
        v = verdict(td, task)
        if v:
            cell[(model, tier, task)][v] += 1
    return cell


if __name__ == '__main__':
    tasks = load_tasks()
    cell = build(tasks)
    configs = sorted({(m, t) for m, t, _ in cell},
                     key=lambda k: (k[0], TIERS.index(k[1]) if k[1] in TIERS else 9))
    rank = {'C': 0, 'R': 1, 'P': 2}

    print(f'{"configuration":26}' + ''.join(f'{t[:9]:>10}' for t in tasks) + '   run/15')
    missing = collections.Counter()
    for m, t in configs:
        row, n = '', 0
        for task in tasks:
            c = cell[(m, t, task)]
            if not c:
                row += f'{"·":>10}'
                missing[(m, t)] += 1
                continue
            best = max(c, key=lambda k: rank[k])
            row += f'{best:>10}'
            n += 1
        print(f'{m + " " + t:26}' + row + f'   {n}/15')

    # A cell can be empty two ways, and they need different actions: no trial on
    # disk (never run) versus a trial whose verdict predates the oracle repair
    # and is therefore unusable (needs re-adjudication, not a new run).
    ondisk = collections.defaultdict(set)
    for td in glob.glob('jobs/*/perfprep-*__*'):
        if any(b in td for b in BAD_JOBS) or td.split('/')[1] not in SCORING:
            continue
        cfg = td + '/config.json'
        if not os.path.exists(cfg):
            continue
        try:
            c = json.load(open(cfg))
        except Exception:
            continue
        ag = c.get('agent') or {}
        m = NAME.get(ag.get('model_name'))
        ti = (ag.get('kwargs') or {}).get('reasoning_effort') or 'default'
        ta = canon(os.path.basename(td).split('__')[0], tasks)
        if m and ta:
            ondisk[(m, ti)].add(ta)
    never = stale = 0
    for (m, ti), _ in missing.items():
        for task in tasks:
            if cell[(m, ti, task)]:
                continue
            if task in ondisk[(m, ti)]:
                stale += 1
            else:
                never += 1
    print(f'\nof {sum(missing.values())} empty cells: {never} never run, '
          f'{stale} run but the verdict predates the oracle repair '
          f'(needs re-adjudication, not a new run)')

    print('\ncells never run, by configuration:')
    for (m, t), k in sorted(missing.items(), key=lambda kv: -kv[1]):
        gaps = [task for task in tasks if not cell[(m, t, task)]]
        print(f'  {m + " " + t:26} {k:2} missing: {", ".join(gaps)}')
    total = len(configs) * len(tasks)
    filled = total - sum(missing.values())
    print(f'\nmatrix {len(configs)} configurations x {len(tasks)} tasks = {total} cells; '
          f'{filled} run ({filled/total:.0%}), {sum(missing.values())} empty')
