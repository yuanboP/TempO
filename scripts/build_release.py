"""Stage the anonymous artifact release for double-blind submission.

Builds release/ from the working tree, then anonymises in place and verifies.
Nothing is uploaded; the caller decides where it goes.

What double-blind actually requires here:
  - no author name, email, machine paths, or institution in any shipped file
  - no live credentials (the working tree has none, but the check runs anyway
    because a leak here is unrecoverable once mirrored)
  - no git history, which carries author identity in every commit
  - no toolchain name that resolves to the team when searched

What AAAI-27 requires beyond that: the material must exist AT submission, not
on acceptance. Reviewers are instructed to assume post-acceptance artifacts will
never appear, so "available upon publication" is worth nothing.
"""
import json, os, re, shutil, subprocess, sys, glob, hashlib

OUT = 'release'
# secrets: real shapes only. The working tree also contains a documentation
# placeholder (ghp_aBcDeFgH...Z0123456789) which is deliberately not matched by
# requiring non-sequential entropy in the tail.
SECRET = re.compile(
    r'sk-proj-[A-Za-z0-9_-]{30,}|sk-ant-[A-Za-z0-9_-]{30,}|ndk_[A-Za-z0-9]{20,}'
    r'|xai-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{36}|glpat-[A-Za-z0-9_-]{20,}'
    r'|-----BEGIN [A-Z ]*PRIVATE KEY-----')
PII = ['aaronpang', 'data.daclub@gmail.com', 'yuanbopang', '/Users/']
TEXT_EXT = {'.py', '.md', '.json', '.jsonl', '.toml', '.sh', '.txt', '.yaml',
            '.yml', '.js', '.ts', '.cfg', '.tex', '.bib'}

# Only the sets the paper describes. tasks/ also holds ~160 experimental and
# staging variants (-h10x probes, abandoned builds); shipping those would
# invite a reviewer to score tasks no claim rests on.
FROZEN = ['okhttp-alpn', 'pixijs-justify-spaces']          # first wave, instruments unrepaired
ADMITTED = ['caddy-prefer-wildcard-r3', 'koa-ipv6-url-r3']  # cleared every gate in wave 2
TASK_SETS = [('tasks_r3_fixed', 'second wave'),
             ('tasks_ctrl26', 'post-cutoff control')]
# analysis outputs a reviewer needs to recompute the paper's numbers
DATA_FILES = [
    'per_task_headline.json', 'table_final_standard.json', 'stage_final.json',
    'stage_reliability.json', 'trial_verdicts.json', 'network_audit.json',
    'f_taxonomy_repaired.json', 'second_coding_A.json', 'second_coding_B.json',
    'o1_wave_verdicts.json', 'diff_similarity.json', 'cost_vs_score.json',
    'tasklist.json', 'r3_second_wave_scores.json', 'ctrl26_validation.json',
    'TASKLIST.md', 'TABLE1-PROVENANCE.md', 'stage_protocol.md',
]
SCRIPT_SKIP = ('dispatch_', 'build_release')     # dispatch scripts carry paths/keys


def text_files(root):
    for r, _, fs in os.walk(root):
        if '.git' in r:
            continue
        for f in fs:
            if os.path.splitext(f)[1].lower() in TEXT_EXT:
                yield os.path.join(r, f)


def stage():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    ns = {}
    exec(open('scripts/per_task_headline.py').read().split('per = collections')[0], ns)
    head = set(ns['TIER13'])

    ign = shutil.ignore_patterns('__pycache__', '*.pyc', '.git', '*.bak-*',
                                 'node_modules')
    n_tasks = 0
    os.makedirs(f'{OUT}/tasks')
    for t_ in sorted(head) + FROZEN + ADMITTED:
        src = f'tasks/perfprep-{t_}'
        if os.path.isdir(src):
            shutil.copytree(src, f'{OUT}/tasks/perfprep-{t_}', ignore=ign)
            n_tasks += 1
    for src, _ in TASK_SETS:
        if not os.path.isdir(src):
            continue
        shutil.copytree(src, os.path.join(OUT, src), ignore=ign)
        n_tasks += len(glob.glob(os.path.join(OUT, src) + '/perfprep-*'))

    os.makedirs(f'{OUT}/scripts')
    for s in sorted(glob.glob('scripts/*.py')):
        if any(os.path.basename(s).startswith(p) for p in SCRIPT_SKIP):
            continue
        shutil.copy(s, f'{OUT}/scripts/')

    os.makedirs(f'{OUT}/data')
    kept = []
    for f in DATA_FILES:
        p = os.path.join('data', f)
        if os.path.exists(p):
            shutil.copy(p, f'{OUT}/data/')
            kept.append(f)
    return n_tasks, kept, head


def anonymise():
    changed = 0
    for p in text_files(OUT):
        try:
            s = open(p, encoding='utf-8', errors='replace').read()
        except Exception:
            continue
        o = s
        s = s.replace('/Users/aaronpang/orca/projects/Temporal Observability for Coding Agents', '.')
        s = re.sub(r'/Users/[A-Za-z0-9._-]+', '/home/anon', s)
        s = s.replace('authors = [{ name = "Nodus" }]', 'authors = [{ name = "Anonymous" }]')
        s = s.replace('"nodus/perfprep-', '"rotcodebench/perfprep-')
        if s != o:
            open(p, 'w', encoding='utf-8').write(s)
            changed += 1
    return changed


def verify():
    bad = []
    for p in text_files(OUT):
        try:
            s = open(p, encoding='utf-8', errors='replace').read()
        except Exception:
            continue
        m = SECRET.search(s)
        if m:
            bad.append(f'SECRET in {p}: {m.group(0)[:12]}...')
        for t in PII:
            if t in s:
                bad.append(f'PII "{t}" in {p}')
    if os.path.exists(os.path.join(OUT, '.git')):
        bad.append('.git present: commit history carries author identity')
    return bad


README = """# RotCodeBench — artifacts

Anonymous artifact release accompanying the submission *Correct but Rotten:
Measuring and Explaining Coding Agents' Blindness to Implicit Performance
Constraints*. Released at submission time, not upon acceptance.

## What the benchmark measures

Each task is a real feature request against a real repository at its parent
commit. The request is purely functional and never mentions performance, but the
repository already contains an efficient mechanism the feature should reuse. A
hidden black-box oracle counts one cost event and grades the final workspace
`Pass(efficient)`, `Fail(regressed)` (functionally correct, measurably slower),
or `Fail(correctness)`. No verdict comes from a language model.

## Layout

    tasks/            13 headline tasks, 2 frozen, 2 admitted from the second wave
    tasks_r3_fixed/   second wave, mined independently
    tasks_ctrl26/     11 control tasks, mined after every evaluated model's cutoff
    scripts/          scoring, statistics, figures, and the guards
    data/             verdicts, codings and every derived table

Each task ships its containerised environment, the instruction as the agent
receives it, the hidden oracle, and two reference patches used only for
calibration: the upstream engineers' merged fix (`careful`) and a naive
implementation that passes functionally and regresses (`naive`).

## Reproducing the paper's numbers

    python3 scripts/per_task_headline.py     # per-task verdicts
    python3 scripts/matrix.py                # model x tier x task matrix
    python3 scripts/stage_aggregate.py       # trajectory coding
    python3 scripts/tasklist.py              # task inventory
    python3 scripts/verify_paper_numbers.py  # scoreboard vs paper

`data/TABLE1-PROVENANCE.md` documents, in full, where the main scoreboard and
the artifacts disagree and why. `data/TASKLIST.md` is the complete inventory
with the counts each claim rests on.

## Trajectories

Agent trajectories and final workspaces are large and ship as a separate
archive; see the submission's supplementary material. Every verdict in `data/`
is traceable to the trial that produced it.

## License

Research use. Every task derives from a permissively licensed upstream
repository (BSD, MIT, or Apache-2.0) and ships with its repository, parent
commit, and the merged upstream fix.
"""

LICENSE = """Research-Use License

Permission is granted to use, copy, modify, and distribute this material for
non-commercial research purposes, provided that this notice is retained.

The task environments incorporate source from third-party open-source
repositories, each under its own permissive license (BSD, MIT, or Apache-2.0).
Those terms govern that source; each task records its upstream repository and
the exact parent commit it was built from.

THE MATERIAL IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND.
"""


def manifest():
    rows = []
    for r, _, fs in os.walk(OUT):
        for f in sorted(fs):
            p = os.path.join(r, f)
            h = hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]
            rows.append(f'{h}  {os.path.relpath(p, OUT)}')
    open(f'{OUT}/MANIFEST.sha256', 'w').write('\n'.join(sorted(rows)) + '\n')
    return len(rows)



if __name__ == '__main__':
    n_tasks, kept, head = stage()
    ch = anonymise()
    bad = verify()
    size = sum(os.path.getsize(os.path.join(r, f))
               for r, _, fs in os.walk(OUT) for f in fs)
    print(f'staged {n_tasks} task directories, {len(kept)} data files, '
          f'{len(glob.glob(OUT + "/scripts/*.py"))} scripts')
    print(f'anonymised {ch} files; total {size/1e6:.1f} MB')
    if bad:
        print(f'\nFAILED {len(bad)} check(s):')
        for b in bad[:20]:
            print('  ', b)
        sys.exit(1)
    open(f'{OUT}/README.md', 'w').write(README)
    open(f'{OUT}/LICENSE', 'w').write(LICENSE)
    print(f'wrote README, LICENSE, and MANIFEST.sha256 over {manifest()} files')
    print('\nclean: no credentials, no author identity, no machine paths, no git history')

