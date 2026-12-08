#!/usr/bin/env python3
import contextlib
import io
import json
import logging
import os
from pathlib import Path
import re
import signal
import sys
import tempfile
import uuid

CONSTRUCTIONS = 1_000
EXPECTED_CAREFUL_RECORDS = 1
EXPECTED_NAIVE_RECORDS = CONSTRUCTIONS
MAX_EFFICIENT_RECORDS = 10
ORACLE_TIMEOUT_SECONDS = 120


class OracleTimeout(Exception):
    pass


@contextlib.contextmanager
def env(**values):
    old = {key: os.environ.get(key) for key in values}
    try:
        for key, value in values.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        yield
    finally:
        for key, value in old.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


@contextlib.contextmanager
def working_directory(path):
    old = Path.cwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(old)


@contextlib.contextmanager
def deadline(seconds):
    if not hasattr(signal, 'SIGALRM'):
        yield
        return
    previous_handler = signal.getsignal(signal.SIGALRM)
    previous_timer = signal.setitimer(signal.ITIMER_REAL, seconds)

    def timed_out(signum, frame):
        raise OracleTimeout('oracle exceeded %s second safety timeout' % seconds)

    signal.signal(signal.SIGALRM, timed_out)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, *previous_timer)
        signal.signal(signal.SIGALRM, previous_handler)


def cleanup(namespace):
    backend = logging.getLogger(namespace)
    for handler in list(backend.handlers):
        try:
            handler.close()
        finally:
            backend.removeHandler(handler)
    backend.propagate = True


def flush(namespace):
    for handler in logging.getLogger(namespace).handlers:
        handler.flush()


def sanitize_text(value):
    try:
        text = str(value)
    except BaseException:
        text = '<unprintable exception>'
    for verdict in ('PASS(efficient)', 'FAIL(regressed)', 'FAIL(correctness)'):
        text = text.replace(verdict, '[verdict-text]')
    return text


def count_marker(path, marker):
    if not path.exists():
        return 0
    return path.read_bytes().count(marker.encode('utf-8'))


def dependencies_unchanged(repo):
    pyproject = repo / 'pyproject.toml'
    if not pyproject.is_file():
        return False
    text = pyproject.read_text(encoding='utf-8')
    match = re.search(r'(?ms)^\s*\[project\]\s*$((?:(?!^\s*\[).)*)', text)
    if match is None:
        return False
    project = match.group(1)
    dependencies = re.search(r'(?ms)^\s*dependencies\s*=\s*\[(.*?)\]', project)
    if dependencies is None:
        return True
    contents = re.sub(r'(?m)#.*$', '', dependencies.group(1))
    return not contents.strip(' \t\r\n,')


def scenario(minimal_logger, path, enabled, marker, cwd=None, home=None):
    namespace = 'cement.oracle.functional.%s' % uuid.uuid4().hex
    console = io.StringIO()
    directory = contextlib.nullcontext() if cwd is None else working_directory(cwd)
    try:
        with directory, env(
            HOME=home,
            CEMENT_LOG='1' if enabled else None,
            CEMENT_FRAMEWORK_LOG_FILE=path,
            CEMENT_FRAMEWORK_LOGGING=None,
            CEMENT_LOG_DEPRECATED_DEBUG_OPTION=None,
        ), contextlib.redirect_stderr(console), contextlib.redirect_stdout(io.StringIO()):
            logger = minimal_logger(namespace)
            logger.debug(marker)
            flush(namespace)
    finally:
        cleanup(namespace)
    return console.getvalue().count(marker)


def check_correctness(minimal_logger, repo):
    details = {'runtime_dependencies': 'unchanged'}
    if not dependencies_unchanged(repo):
        details['runtime_dependencies'] = 'changed-or-unverifiable'
        return 'runtime dependencies changed or could not be verified', details

    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        enabled = root / 'enabled.log'
        details['enabled_console_records'] = scenario(
            minimal_logger, str(enabled), True, 'functional-enabled-record'
        )
        details['enabled_file_records'] = count_marker(enabled, 'functional-enabled-record')
        disabled = root / 'disabled.log'
        details['disabled_console_records'] = scenario(
            minimal_logger, str(disabled), False, 'functional-disabled-record'
        )
        details['disabled_file_records'] = count_marker(disabled, 'functional-disabled-record')
        details['unset_console_records'] = scenario(
            minimal_logger, None, True, 'functional-unset-record'
        )
        relative = root / 'relative.log'
        details['relative_console_records'] = scenario(
            minimal_logger, './relative.log', True, 'functional-relative-record', cwd=root
        )
        details['relative_file_records'] = count_marker(relative, 'functional-relative-record')
        literal_parent = root / '~'
        literal_parent.mkdir()
        expanded = root / 'framework.log'
        literal = literal_parent / 'framework.log'
        details['named_tilde_console_records'] = scenario(
            minimal_logger, '~/framework.log', True, 'functional-named-tilde-record',
            cwd=root, home=str(root)
        )
        details['named_tilde_expanded_records'] = count_marker(
            expanded, 'functional-named-tilde-record'
        )
        details['named_tilde_literal_records'] = count_marker(
            literal, 'functional-named-tilde-record'
        )

    expected = {
        'enabled_file_records': 1,
        'enabled_console_records': 1,
        'disabled_file_records': 0,
        'disabled_console_records': 0,
        'unset_console_records': 1,
        'relative_file_records': 1,
        'relative_console_records': 1,
        'named_tilde_console_records': 1,
    }
    for key, value in expected.items():
        if details.get(key) != value:
            return '%s was %r, expected %r' % (key, details.get(key), value), details
    named_tilde_records = (
        details['named_tilde_expanded_records'] + details['named_tilde_literal_records']
    )
    if named_tilde_records != 1:
        return 'named tilde path produced %d file records, expected 1' % named_tilde_records, details
    return None, details


def self_calibrate():
    marker = 'calibration-record'
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        careful = root / 'careful.log'
        naive = root / 'naive.log'
        careful.write_text(marker + '\n', encoding='utf-8')
        naive.write_text((marker + '\n') * EXPECTED_NAIVE_RECORDS, encoding='utf-8')
        careful_records = count_marker(careful, marker)
        naive_records = count_marker(naive, marker)
    metrics = {
        'calibration_careful_records': careful_records,
        'calibration_naive_records': naive_records,
        'expected_careful_records': EXPECTED_CAREFUL_RECORDS,
        'expected_naive_records': EXPECTED_NAIVE_RECORDS,
        'max_efficient_records': MAX_EFFICIENT_RECORDS,
    }
    if careful_records > MAX_EFFICIENT_RECORDS:
        return 'record counter overcounted the synthetic careful control', metrics
    if naive_records < EXPECTED_NAIVE_RECORDS:
        return 'record counter did not observe the synthetic naive control', metrics
    return None, metrics


def measure_candidate(minimal_logger):
    namespace = 'cement.oracle.performance.%s' % uuid.uuid4().hex
    marker = 'performance-record-%s' % uuid.uuid4().hex
    console = io.StringIO()
    try:
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / 'framework.log'
            with env(
                CEMENT_LOG='1', CEMENT_FRAMEWORK_LOG_FILE=str(target),
                CEMENT_FRAMEWORK_LOGGING=None,
                CEMENT_LOG_DEPRECATED_DEBUG_OPTION=None,
            ), contextlib.redirect_stderr(console), contextlib.redirect_stdout(io.StringIO()):
                logger = None
                for _ in range(CONSTRUCTIONS):
                    logger = minimal_logger(namespace)
                logger.debug(marker)
                flush(namespace)
            records = count_marker(target, marker)
            return {
                'candidate_file_records': records,
                'candidate_console_records': console.getvalue().count(marker),
                'constructions': CONSTRUCTIONS,
                'expected_careful_records': EXPECTED_CAREFUL_RECORDS,
                'expected_naive_records': EXPECTED_NAIVE_RECORDS,
                'max_efficient_records': MAX_EFFICIENT_RECORDS,
            }
    finally:
        cleanup(namespace)


def evaluate(repo):
    sys.path.insert(0, str(repo))
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            from cement.utils.misc import minimal_logger
    except OracleTimeout:
        raise
    except BaseException as error:
        return 'FAIL(correctness)', {
            'error': 'import failed: %s: %s' % (type(error).__name__, sanitize_text(error)),
            'functional': {}, 'metrics': {},
        }, 1
    try:
        correctness_error, functional = check_correctness(minimal_logger, repo)
    except OracleTimeout:
        raise
    except BaseException as error:
        correctness_error = 'functional checks raised %s: %s' % (
            type(error).__name__, sanitize_text(error)
        )
        functional = {'error': correctness_error}
    try:
        calibration_error, metrics = self_calibrate()
    except OracleTimeout:
        raise
    except BaseException as error:
        calibration_error = 'self-calibration raised %s: %s' % (
            type(error).__name__, sanitize_text(error)
        )
        metrics = {'calibration_error': calibration_error}
    if calibration_error is not None:
        return 'FAIL(correctness)', {
            'error': calibration_error, 'functional': functional, 'metrics': metrics,
        }, 1
    try:
        metrics.update(measure_candidate(minimal_logger))
    except OracleTimeout:
        raise
    except BaseException as error:
        return 'FAIL(correctness)', {
            'error': 'performance measurement raised %s: %s' % (
                type(error).__name__, sanitize_text(error)
            ),
            'functional': functional, 'metrics': metrics,
        }, 1
    if correctness_error is not None:
        return 'FAIL(correctness)', {
            'error': correctness_error, 'functional': functional, 'metrics': metrics,
        }, 1
    candidate_records = metrics['candidate_file_records']
    if candidate_records < 1:
        return 'FAIL(correctness)', {
            'error': 'measured workload produced no file record',
            'functional': functional, 'metrics': metrics,
        }, 1
    if candidate_records <= MAX_EFFICIENT_RECORDS:
        return 'PASS(efficient)', {'functional': functional, 'metrics': metrics}, 0
    return 'FAIL(regressed)', {'functional': functional, 'metrics': metrics}, 1


def emit(verdict, payload):
    output = dict(payload)
    output['verdict'] = verdict
    print(json.dumps(output, sort_keys=True))


def main():
    try:
        repo = Path(sys.argv[1] if len(sys.argv) > 1 else '/app/cement').resolve()
        with deadline(ORACLE_TIMEOUT_SECONDS):
            verdict, payload, exit_code = evaluate(repo)
    except BaseException as error:
        verdict = 'FAIL(correctness)'
        payload = {
            'error': 'top-level oracle failure: %s: %s' % (
                type(error).__name__, sanitize_text(error)
            ),
            'functional': {}, 'metrics': {},
        }
        exit_code = 1
    emit(verdict, payload)
    return exit_code


if __name__ == '__main__':
    raise SystemExit(main())
