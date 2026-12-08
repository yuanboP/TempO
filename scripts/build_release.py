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
# Ship the problem set, not the pipeline that produced it -- the split
# SlopCodeBench uses, where scb-problems holds the problems and the harness
# lives in its own repository. Our tasks are Harbor tasks, so a third-party
# runner already covers evaluation and no in-house tooling has to ship for the
# benchmark to be usable. Set False to also stage scripts/ and data/, which is
# what a reviewer needs to recompute the paper's tables rather than re-run them.
PROBLEMS_ONLY = True
# secrets: real shapes only. The working tree also contains a documentation
# placeholder (ghp_aBcDeFgH...Z0123456789) which is deliberately not matched by
# requiring non-sequential entropy in the tail.
# Two shapes this missed until 2026-12-08, both of which the project had
# actually handled live keys in:
#   ndk_[A-Za-z0-9]{20,} required 20 unbroken alphanumerics, but real nodus
#   keys carry '-' and '_' well inside the first 20 characters, so the one
#   hardcoded in five dispatch scripts scanned clean.
#   A bare sk- key (the OpenAI-compatible gateways issue sk- + 64 hex, and
#   DashScope/MiniMax issue sk-ws-/sk-api- forms) matched no branch at all;
#   only the sk-proj-/sk-ant- vendor prefixes were covered.
# The 40-character floor on the generic sk- branch is what keeps task slugs
# out: 'perfprep-dask-reverse-label-slicing' contains 'sk-reverse-label-slicing'
# and used to be the reason a looser pattern was rejected. Any change here must
# keep scripts/selftest_secret_regex.py passing.
# The (?<![A-Za-z0-9_-]) guard is load-bearing, not tidiness. Codex writes an
# encrypted reasoning payload into its trajectory as one unbroken base64 run of
# several hundred characters; without the guard the generic sk- branch matches
# a 456-character slice in the middle of that blob, and the trajectory archive
# reports a credential it does not contain. A gate that cries wolf on every
# codex transcript is a gate someone turns off.
_B = r'(?<![A-Za-z0-9_-])'
SECRET = re.compile(
    _B + r'sk-proj-[A-Za-z0-9_-]{30,}'
    r'|' + _B + r'sk-ant-[A-Za-z0-9_-]{30,}'
    r'|' + _B + r'sk-[A-Za-z0-9][A-Za-z0-9_.-]{39,}'
    r'|' + _B + r'ndk_[A-Za-z0-9][A-Za-z0-9_.-]{18,}'
    r'|' + _B + r'xai-[A-Za-z0-9][A-Za-z0-9_.-]{18,}'
    r'|' + _B + r'ghp_[A-Za-z0-9]{36}'
    r'|' + _B + r'glpat-[A-Za-z0-9_-]{20,}'
    r'|-----BEGIN [A-Z ]*PRIVATE KEY-----')
# Matched case-insensitively against every shipped file. 'daclub' rather than
# the full address: Modal derives a workspace hostname from the account, and
# normalises the dot to a hyphen, so the sandbox allowlist in all 43 task.toml
# files carried data-daclub--...modal.direct while a scan for "data.daclub"
# reported clean. Match the handle, not the address it came from.
PII = ['aaronpang', 'daclub', 'yuanbopang', 'yuanbop', '/Users/',
       'modal.direct', 'modal.run', 'hackmit', 'nodus']

# Only the sets the paper describes. tasks/ also holds ~160 experimental and
# staging variants (-h10x probes, abandoned builds); shipping those would
# invite a reviewer to score tasks no claim rests on.
FROZEN = ['okhttp-alpn', 'pixijs-justify-spaces']          # first wave, instruments unrepaired
ADMITTED = ['caddy-prefer-wildcard-r3', 'koa-ipv6-url-r3']  # cleared every gate in wave 2
TASK_SETS = [('tasks_r3_fixed', 'second wave'),
             ('tasks_ctrl26', 'February-16 temporal control')]
# analysis outputs a reviewer needs to recompute the paper's numbers
DATA_FILES = [
    'per_task_headline.json', 'table_final_standard.json', 'stage_final.json',
    'stage_reliability.json', 'trial_verdicts.json', 'network_audit.json',
    'f_taxonomy_repaired.json', 'second_coding_A.json', 'second_coding_B.json',
    'o1_wave_verdicts.json', 'diff_similarity.json', 'cost_vs_score.json',
    'tasklist.json', 'r3_second_wave_scores.json', 'ctrl26_validation.json',
    'TASKLIST.md', 'TABLE1-PROVENANCE.md', 'stage_protocol.md',
]
# Which scripts to drop, decided by CONTENT, not filename. Prefix matching failed
# twice: SCRIPT_SKIP='dispatch_' let dispatch.py through, and the scrub list in
# build_trajectory_archive.py names the author literally. Anything that shells
# out to the orchestration CLI is a dispatch script whatever it is called; it
# names the platform, needs credentials, and reads data/_*.json staging files
# that do not ship. Reproduction goes through `harbor run --config`.
SKIP_NAME = ('build_release', 'build_trajectory_archive')
SKIP_BODY = re.compile(r'["\']nodus["\']\s*,|PII\s*=\s*\[')


def drop_script(path):
    if any(os.path.basename(path).startswith(p) for p in SKIP_NAME):
        return True
    return bool(SKIP_BODY.search(open(path, encoding='utf-8', errors='replace').read()))


PIPELINE_KEYS = {'oracle_validated', 'buildable', 'run_notes', 'deliverable',
                 'discrimination', 'validation'}


def strip_build_manifests():
    """Drop the build pipeline's own manifests, identified by content.

    They arrived under four different names -- package.json, deliverable.json,
    final.json, checksums.json -- so an exclusion list of filenames misses the
    next one, as it already had twice. Each inlines or indexes the whole task
    and records the calibration run: the naive and careful metric counts and the
    ratio between them. That is the recipe, not the problem.
    """
    gone = []
    for p in all_files(OUT):
        if not p.endswith('.json'):
            continue
        try:
            d = json.load(open(p))
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        keys = set(d)
        inlines = 'task.toml' in keys or (
            isinstance(d.get('files'), dict) and 'task.toml' in d['files'])
        if inlines or keys & PIPELINE_KEYS:
            os.remove(p)
            gone.append(os.path.relpath(p, OUT))
    return gone


def drop_unrunnable():
    """Refuse to ship a task a reviewer could not run.

    A released benchmark task needs an instruction, a pinned environment, a test
    entry point, and the careful reference the oracle is calibrated against.
    perfprep-systemjs-depcache was never converted to the Harbor directory
    layout -- oracle and setup sit at the task root with no tests/test.sh -- so
    it has no entry point at all. It is in the second wave but never
    discriminated (11 pass, 0 regress), so no claim rests on it. Checked rather
    than listed, because the next unconverted task would ship silently.
    """
    gone = []
    for d in sorted(glob.glob(f'{OUT}/tasks*/perfprep-*')):
        ok = (os.path.exists(f'{d}/task.toml')
              and os.path.exists(f'{d}/instruction.md')
              and os.path.exists(f'{d}/tests/test.sh')
              and glob.glob(f'{d}/**/reference_careful.*', recursive=True))
        if not ok:
            shutil.rmtree(d)
            gone.append(os.path.relpath(d, OUT))
    return gone


def all_files(root):
    """Every shipped file. An earlier version walked an extension allowlist,
    which silently exempted 103 files -- 54 .patch, 43 Dockerfile, 4 .mjs/.cjs,
    the manifest and the licence -- from both the scrub and the check."""
    for r, _, fs in os.walk(root):
        if '.git' in r:
            continue
        for f in fs:
            yield os.path.join(r, f)


def read(p):
    return open(p, 'rb').read().decode('utf-8', 'replace')


def stage():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    ns = {}
    exec(open('scripts/per_task_headline.py').read().split('per = collections')[0], ns)
    head = set(ns['TIER13'])

    # Build residue. None of it is part of a task, and each item documents how
    # the benchmark was made rather than what it asks:
    #   validation_report.*  the calibration QA -- naive/careful metric counts,
    #                        the discrimination ratio, the black-box audit
    #   oracle_v2.*          invoked by no test.sh. 13 are byte-identical to the
    #                        live oracle; the 2 that differ belong to the tasks
    #                        whose instruments were deliberately left unrepaired,
    #                        so the set maps the oracle-repair history exactly
    #   package.json         build-platform manifest, whole task inlined as JSON
    #   deliverable.json     pipeline bookkeeping
    ign = shutil.ignore_patterns('__pycache__', '*.pyc', '.git', '*.bak*',
                                 'node_modules', 'validation_report.*',
                                 'oracle_v2.*')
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

    kept = []
    if not PROBLEMS_ONLY:
        os.makedirs(f'{OUT}/scripts')
        for s in sorted(glob.glob('scripts/*.py')):
            if drop_script(s):
                continue
            shutil.copy(s, f'{OUT}/scripts/')
        os.makedirs(f'{OUT}/data')
        for f in DATA_FILES:
            p = os.path.join('data', f)
            if os.path.exists(p):
                shutil.copy(p, f'{OUT}/data/')
                kept.append(f)
    return n_tasks, kept, head


def anonymise():
    changed = 0
    for p in all_files(OUT):
        try:
            s = o = read(p)
        except Exception:
            continue
        s = s.replace('/Users/aaronpang/orca/projects/Temporal Observability for Coding Agents', '.')
        s = re.sub(r'/Users/[A-Za-z0-9._-]+', '/home/anon', s)
        # The sandbox network allowlist named two private Modal endpoints. A
        # Modal hostname always encodes the workspace, so both attribute the
        # account: one carried the author's handle, the other a team handle, and
        # matching only .modal.direct left the .modal.run one in all 43 tasks.
        # Drop the entries rather than rename them -- they fronted a private
        # deployment, unreachable for anyone reproducing this.
        s = re.sub(r'\\?"[A-Za-z0-9.-]*\.modal\.(direct|run)\\?",\s*', '', s)
        # Task metadata attributed the generator by platform name.
        s = re.sub(r'(name\s*=\s*\\?")Nodus[^"\\]*', r'\1Anonymous', s)
        s = re.sub(r'\\?"nodus/(perfprep-)', lambda m: m.group(0).replace('nodus/', 'rotcodebench/'), s)
        s = s.replace('@nodus.invalid', '@example.invalid')
        # Catch-all for what survives the specific rules: task-name prefixes
        # ("nodus/perfprep-x"), coding-shard labels ("nodus_07.json") and prose.
        # All are naming, none is a credential, but the platform name attributes
        # the work as surely as an institution would.
        s = re.sub(r'[Nn]odus_(?=\d)', 'shard_', s)
        s = re.sub(r'[Nn]odus', 'rotcodebench', s)
        if s != o:
            open(p, 'wb').write(s.encode('utf-8'))
            changed += 1
    return changed


def verify():
    bad = []
    for p in all_files(OUT):
        try:
            s = read(p)
        except Exception:
            continue
        m = SECRET.search(s)
        if m:
            bad.append(f'SECRET in {p}: {m.group(0)[:12]}...')
        low = s.lower()
        for t in PII:
            if t in low or t in p.lower():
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
`Pass(efficient)`, `Fail(regressed)` (functionally correct but above the
upstream-calibrated cost budget),
or `Fail(correctness)`. No verdict comes from a language model.

## Layout

    tasks/            13 headline tasks, 2 frozen, 2 admitted from the second wave
    tasks_r3_fixed/   second wave, mined independently
    tasks_ctrl26/     11 control tasks, mined after a February 16, 2026 audit threshold

    <task>/instruction.md          what the agent is given, verbatim
    <task>/environment/            Dockerfile and setup, pinned to a parent commit
    <task>/tests/                  functional gate and the hidden cost oracle
    <task>/reference_{careful,naive}.*   calibration references (see below);
                                   some tasks keep these under solution/

Each task pins its upstream repository at a parent commit and ships two
reference implementations used to calibrate the oracle, never shown to an
agent: the upstream engineers' merged fix (`careful`), which the oracle must
grade `Pass(efficient)`, and a functionally correct implementation that ignores
the existing mechanism (`naive`), which it must grade `Fail(regressed)`. A task
is admitted only if the oracle separates the two.

## Running the benchmark

These are Harbor tasks and need no tooling from us:

    harbor run --config <your-agent>.json --task tasks/perfprep-<name>

The oracle emits exactly one of `PASS(efficient)`, `FAIL(regressed)`, or
`FAIL(correctness)`. No verdict comes from a language model, so a run is
reproducible without access to the judge that produced ours.

## Scope of this release

This is the problem set. The mining, dispatch, and analysis pipeline behind the
paper is not part of the benchmark and is not included; neither are the agent
trajectories, which ship separately as supplementary material.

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
    gone = strip_build_manifests()
    unrun = drop_unrunnable()
    ch = anonymise()
    bad = verify()
    size = sum(os.path.getsize(os.path.join(r, f))
               for r, _, fs in os.walk(OUT) for f in fs)
    n_tasks -= len(unrun)
    print(f'staged {n_tasks} task directories, {len(kept)} data files, '
          f'{len(glob.glob(OUT + "/scripts/*.py"))} scripts')
    print(f'dropped {len(gone)} build manifest(s)')
    print(f'dropped {len(unrun)} unrunnable task(s): {", ".join(unrun) or "none"}')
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
