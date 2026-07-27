"""Regenerate the task inventory from jobs/ and tasks*/ rather than from memory.

Two traps this encodes, both of which produced wrong counts before:
  - trial directories truncate long task names, so `perfprep-ansible-mount-\
facts-ded__x` must still match `ansible-mount-facts-dedup`; match by prefix in
    both directions.
  - the lunamax-r3-deadkey-401 job ran with a dead API key, so its trials are
    empty runs whose verdicts read as failures. Excluded everywhere.
"""
import glob, os, re, json, collections

PAT = re.compile(r'"verdict":\s*"(PASS[^"]*|FAIL[^"]*)"'
                 r'|VERDICT:?\s+(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))',
                 re.M)
BAD_JOBS = ('deadkey',)


def verdict(td):
    p = td + '/verifier/test-stdout.txt'
    if not os.path.exists(p):
        return None
    ms = PAT.findall(open(p, errors='replace').read())
    if not ms:
        return None
    a, b = ms[-1]
    v = a or b
    return 'P' if v.startswith('PASS') else ('R' if 'regress' in v else 'C')


def tally(task_names):
    agg = collections.defaultdict(collections.Counter)
    jobs = collections.defaultdict(set)
    for td in glob.glob('jobs/*/perfprep-*__*'):
        if any(b in td for b in BAD_JOBS):
            continue
        stem = re.sub(r'-r3$|-r$', '',
                      os.path.basename(td).split('__')[0].replace('perfprep-', ''))
        t = next((x for x in task_names
                  if x.startswith(stem) or stem.startswith(x)), None)
        if not t:
            continue
        v = verdict(td)
        if v:
            agg[t][v] += 1
            jobs[t].add(td.split('/')[1])
    return agg, jobs


def names(d):
    return sorted(os.path.basename(x.rstrip('/')).replace('perfprep-', '')
                  for x in glob.glob(d + '/*/'))


if __name__ == '__main__':
    ns = {}
    exec(open('scripts/per_task_headline.py').read().split('per = collections')[0], ns)
    head = ns['TIER13']
    r3 = names('tasks_r3_fixed')
    ctrl = names('tasks_ctrl26')

    agg, jobs = tally(r3)
    disc = [t for t in r3 if agg[t]['R']]
    scored = [t for t in r3 if sum(agg[t].values())]

    print(f'headline (full coverage, all headline numbers) : {len(head)}')
    print(f'second wave built                              : {len(r3)}')
    print(f'  of those, scored at all                      : {len(scored)}')
    print(f'  of those, discriminative (ever rot)          : {len(disc)} -> {disc}')
    print(f'post-cutoff control                            : {len(ctrl)}')
    print(f'\ntasks passing all four admission gates        : {len(head) + len(disc)}')
    for t in disc:
        c = agg[t]
        print(f'   {t:26} P={c["P"]:3} R={c["R"]:3} C={c["C"]:3} '
              f'over {len(jobs[t])} jobs')
    json.dump({'headline': head, 'second_wave_discriminative': disc,
               'second_wave_built': r3, 'control': ctrl,
               'second_wave_counts': {t: dict(agg[t]) for t in r3}},
              open('data/tasklist.json', 'w'), indent=1)
    print('\nwrote data/tasklist.json')
