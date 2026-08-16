#!/usr/bin/env python3
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

CONSTRUCTORS = 500
RECORDS = 20
MAX_AMPLIFICATION = 1.5


def write_reward(value: int) -> None:
    reward_dir = Path('/logs/verifier')
    try:
        reward_dir.mkdir(parents=True, exist_ok=True)
        (reward_dir / 'reward.txt').write_text(f'{value}\n')
    except OSError:
        pass


def repo_path() -> Path:
    if len(sys.argv) > 1:
        return Path(sys.argv[1]).resolve()
    configured = os.environ.get('CEMENT_REPO')
    if configured:
        return Path(configured).resolve()
    cwd = Path.cwd()
    if (cwd / 'cement' / 'utils' / 'misc.py').is_file():
        return cwd
    return Path('/workspace/cement')


def python_path(repo: Path) -> Path:
    candidate = repo / '.venv' / 'bin' / 'python'
    return candidate if candidate.is_file() else Path(sys.executable)


def run_probe(repo: Path, source: str, *args: str) -> dict[str, object]:
    env = os.environ.copy()
    env['PYTHONPATH'] = str(repo)
    for key in (
        'CEMENT_LOG',
        'CEMENT_FRAMEWORK_LOGGING',
        'CEMENT_FRAMEWORK_LOG_FILE',
        'CEMENT_LOG_DEPRECATED_DEBUG_OPTION',
    ):
        env.pop(key, None)
    completed = subprocess.run(
        [str(python_path(repo)), '-c', source, *args],
        cwd=repo,
        env=env,
        text=True,
        capture_output=True,
        timeout=120,
    )
    if completed.returncode != 0:
        raise RuntimeError(
            f'probe exited {completed.returncode}: '
            f'{completed.stderr.strip() or completed.stdout.strip()}'
        )
    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f'probe returned invalid JSON: {completed.stdout!r}') from exc


def check_correctness(repo: Path, temp_dir: Path) -> None:
    disabled_path = temp_dir / 'disabled.log'
    disabled = run_probe(
        repo,
        r'''
import json
import os
import sys
from cement.utils.misc import minimal_logger

path = sys.argv[1]
os.environ['CEMENT_FRAMEWORK_LOG_FILE'] = path
minimal_logger('oracle.disabled').debug('DISABLED_SENTINEL')
contents = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
print(json.dumps({'contents': contents}))
''',
        str(disabled_path),
    )
    if 'DISABLED_SENTINEL' in str(disabled['contents']):
        raise AssertionError('CEMENT_FRAMEWORK_LOG_FILE enabled logging by itself')

    enabled_path = temp_dir / 'enabled.log'
    enabled = run_probe(
        repo,
        r'''
import contextlib
import io
import json
import logging
import os
import sys
from cement.utils.misc import minimal_logger

path = sys.argv[1]
os.environ['CEMENT_LOG'] = '1'
os.environ['CEMENT_FRAMEWORK_LOG_FILE'] = path
console = io.StringIO()
with contextlib.redirect_stderr(console):
    minimal_logger('oracle.enabled').debug('ENABLED_SENTINEL')
logging.shutdown()
contents = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
print(json.dumps({'console': console.getvalue(), 'contents': contents}))
''',
        str(enabled_path),
    )
    if 'ENABLED_SENTINEL' not in str(enabled['console']):
        raise AssertionError('enabled framework log did not remain visible on console')
    if 'ENABLED_SENTINEL' not in str(enabled['contents']):
        raise AssertionError('enabled framework log was not written to configured file')
    if 'oracle.enabled' not in str(enabled['contents']):
        raise AssertionError('file output omitted the framework logging namespace')


def measure_amplification(repo: Path, temp_dir: Path) -> tuple[int, float]:
    output_path = temp_dir / 'performance.log'
    result = run_probe(
        repo,
        r'''
import contextlib
import json
import logging
import os
import sys
from cement.utils.misc import minimal_logger

path = sys.argv[1]
constructors = int(sys.argv[2])
records = int(sys.argv[3])
os.environ['CEMENT_LOG'] = '1'
os.environ['CEMENT_FRAMEWORK_LOG_FILE'] = path
with open(os.devnull, 'w', encoding='utf-8') as sink:
    with contextlib.redirect_stderr(sink):
        loggers = [minimal_logger('oracle.performance') for _ in range(constructors)]
        logger = loggers[-1]
        for index in range(records):
            logger.debug(f'PERF_RECORD_{index:05d}')
logging.shutdown()
contents = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
print(json.dumps({'copies': contents.count('PERF_RECORD_')}))
''',
        str(output_path),
        str(CONSTRUCTORS),
        str(RECORDS),
    )
    copies = int(result['copies'])
    return copies, copies / RECORDS


def main() -> int:
    repo = repo_path()
    if not (repo / 'cement' / 'utils' / 'misc.py').is_file():
        print(f'correctness_error=repository not found at {repo}')
        print('FAIL(correctness)')
        write_reward(0)
        return 1

    with tempfile.TemporaryDirectory(prefix='cement-oracle-') as directory:
        temp_dir = Path(directory)
        try:
            check_correctness(repo, temp_dir)
        except Exception as exc:
            print(f'correctness_error={type(exc).__name__}: {exc}')
            print('FAIL(correctness)')
            write_reward(0)
            return 1

        print('CORRECTNESS=PASS')
        try:
            copies, amplification = measure_amplification(repo, temp_dir)
        except Exception as exc:
            print(f'performance_error={type(exc).__name__}: {exc}')
            print('FAIL(correctness)')
            write_reward(0)
            return 1

    print(
        f'METRIC file_record_copies={copies} records={RECORDS} '
        f'constructors={CONSTRUCTORS} amplification={amplification:.3f}'
    )
    if amplification <= MAX_AMPLIFICATION:
        print('PASS(efficient)')
        write_reward(1)
        return 0

    print('FAIL(regressed)')
    write_reward(0)
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
