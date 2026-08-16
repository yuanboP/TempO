"""Is any scoreboard cell still built by merging more than one run per task?

A rerun always happened because the earlier run was faulty, so a cell that
silently pools both is reporting a mixture the paper never describes. This
walks the cell -> job map and counts, for every (model, tier, task) triple,
how many trials carry a verdict.

Duplicates are split into two kinds, because only one of them matters:
agreeing duplicates leave the cell's number untouched no matter which rule
resolves them, while conflicting ones are decided by the merge rule alone --
those are the triples where "best of two" and "latest of two" disagree.

Trial directory names are truncated, so a trial is matched to the longest pool
task name it prefixes.

Run: python3 scripts/duplicate_runs_audit.py
"""
import collections, glob, json, os, re

VERD = re.compile(r"PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)")
SHORT = {"PASS(efficient)": "P", "FAIL(regressed)": "R", "FAIL(correctness)": "C"}

ns = {}
exec(open('scripts/pool24_map.py').read().split('def tasks')[0], ns)
WAVE1, WAVE2, SUPERSEDED, POOL, WAVE2_DIR = (ns["WAVE1"], ns["WAVE2"], ns["SUPERSEDED"],
                                           ns['POOL'], ns['WAVE2_DIR'])

pool = sorted(os.path.basename(d).replace("perfprep-", "")
              for d in glob.glob(f"{POOL}/perfprep-*"))
w2 = {os.path.basename(d).replace("perfprep-", "")
      for d in glob.glob(f"{WAVE2_DIR}/perfprep-*")}
w1 = [t for t in pool if t not in w2]
w2 = sorted(w2)


def match(nm):
    """Trial dir names are cut short; take the longest pool task it prefixes."""
    hits = [t for t in pool if t.startswith(nm) or nm.startswith(t)]
    return max(hits, key=len) if hits else None


def verdicts(jobs, want):
    """task -> [(verdict, job)] for every trial that produced one."""
    out = collections.defaultdict(list)
    for job in jobs:
        if job in SUPERSEDED:
            continue
        for td in glob.glob(f"jobs/{job}/perfprep-*__*"):
            t = match(os.path.basename(td).split("__")[0].replace("perfprep-", ""))
            if t not in want:
                continue
            try:
                m = VERD.search(open(f"{td}/verifier/test-stdout.txt", errors="replace").read())
            except OSError:
                continue
            if m:
                out[t].append((SHORT[m.group(0)], job))
    return out


rows, pairs = [], collections.Counter()
tot_dup = tot_conf = tot_triples = 0
for key in sorted(set(WAVE1) | set(WAVE2)):
    per = verdicts(WAVE1.get(key, []), w1)
    per.update(verdicts(WAVE2.get(key, []), w2))
    dup = {t: v for t, v in per.items() if len(v) > 1}
    conf = {t: v for t, v in dup.items() if len({x[0] for x in v}) > 1}
    tot_triples += len(per)
    tot_dup += len(dup)
    tot_conf += len(conf)
    for t, v in dup.items():
        pairs[tuple(sorted({j for _, j in v}))] += 1
    rows.append((key, len(per), len(dup), len(conf), conf))

print(f'{"cell":32}{"tasks":>6}{"dup":>5}{"conflict":>9}')
for key, n, d, c, conf in rows:
    mark = '   <-- 合并规则在决定结果' if c else ''
    print(f'{key[0]+" "+str(key[1]):32}{n:>6}{d:>5}{c:>9}{mark}')
    for t, v in sorted(conf.items()):
        print(f'      {t:36}' + '  '.join(f'{a}@{b}' for a, b in v))

print(f'\n(model,tier,task) triples with a verdict: {tot_triples}')
print(f'  of those run more than once: {tot_dup}')
print(f'  of those where the runs disagree: {tot_conf}')
if pairs:
    print('\njob pairs producing duplicates:')
    for p, n in pairs.most_common():
        print(f'  {n:3}  {" + ".join(p)}')
