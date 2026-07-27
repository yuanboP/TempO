"""Package agent trajectories and verdicts for anonymous hosting.

Ships what a reviewer needs to audit any verdict: the agent's own log, the
verifier output that graded it, and the trial config recording model, tier and
harness. Final workspaces are excluded -- they are ~48 of the 49 GB and are
reconstructible from the task's parent commit plus the trial's diff.

Anonymisation matters more here than in the code release, because agent logs
quote absolute paths, environment variables, and occasionally whatever the
sandbox printed. Every shipped file is scrubbed and then re-checked.
"""
import os, re, glob, json, sys, tarfile, io, hashlib

OUT = 'release_trajectories.tar.gz'
SECRET = re.compile(
    r'sk-proj-[A-Za-z0-9_-]{30,}|sk-ant-[A-Za-z0-9_-]{30,}|ndk_[A-Za-z0-9]{20,}'
    r'|xai-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{36}|eyJ[A-Za-z0-9_-]{30,}\.[A-Za-z0-9_-]{20,}'
    r'|-----BEGIN [A-Z ]*PRIVATE KEY-----')
PII = re.compile(r'/Users/[A-Za-z0-9._-]+|aaronpang|data\.daclub@gmail\.com|yuanbopang')
KEEP = ('claude-code.txt', 'codex.txt', 'trajectory.json', 'test-stdout.txt',
        'config.json')


def scrub(b):
    s = b.decode('utf-8', errors='replace')
    s = s.replace('/Users/aaronpang/orca/projects/Temporal Observability for Coding Agents', '.')
    s = PII.sub('/home/anon', s)
    s = SECRET.sub('<REDACTED>', s)
    return s.encode('utf-8')


if __name__ == '__main__':
    ns = {}
    exec(open('scripts/per_task_headline.py').read().split('per = collections')[0], ns)
    SCORING = set(ns['SCORING'])
    n = skipped = leaks = 0
    with tarfile.open(OUT, 'w:gz') as tar:
        for td in sorted(glob.glob('jobs/*/perfprep-*__*')):
            job = td.split('/')[1]
            if job not in SCORING and '-r3' not in job and not job.startswith('r3-'):
                continue
            for p in glob.glob(td + '/**/*', recursive=True):
                if not os.path.isfile(p) or os.path.basename(p) not in KEEP:
                    continue
                if os.path.getsize(p) > 40_000_000:
                    skipped += 1
                    continue
                try:
                    data = scrub(open(p, 'rb').read())
                except Exception:
                    skipped += 1
                    continue
                if SECRET.search(data.decode('utf-8', 'replace')):
                    leaks += 1
                    continue
                ti = tarfile.TarInfo(os.path.relpath(p, 'jobs'))
                ti.size = len(data)
                ti.mtime = 0
                ti.uid = ti.gid = 0
                ti.uname = ti.gname = ''
                tar.addfile(ti, io.BytesIO(data))
                n += 1
    print(f'{n} files archived, {skipped} skipped (oversize/unreadable), '
          f'{leaks} dropped for surviving redaction')
    print(f'{OUT}: {os.path.getsize(OUT)/1e6:.0f} MB')
