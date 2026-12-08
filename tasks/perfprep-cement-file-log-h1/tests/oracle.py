#!/usr/bin/env python3
import contextlib
import io
import json
import logging
import os
from pathlib import Path
import sys
import tempfile
import time
import uuid

CONSTRUCTIONS = 1_000
LOGICAL_RECORDS = 100_000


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


def cleanup(namespace):
    backend = logging.getLogger(namespace)
    for handler in list(backend.handlers):
        handler.close()
        backend.removeHandler(handler)
    backend.propagate = True


def flush(namespace):
    for handler in logging.getLogger(namespace).handlers:
        handler.flush()


def fd_count(target=None):
    root = Path('/proc/self/fd')
    if not root.is_dir():
        return None
    if target is None:
        return len(list(root.iterdir()))
    target = target.resolve(strict=False)
    count = 0
    for descriptor in root.iterdir():
        try:
            count += descriptor.resolve(strict=True) == target
        except (FileNotFoundError, OSError):
            pass
    return count


def dependencies_unchanged(repo):
    text = (repo / 'pyproject.toml').read_text()
    try:
        project = text.split('[project]', 1)[1].split('\n[', 1)[0]
    except IndexError:
        return False
    return 'dependencies=[]' in ''.join(project.split())


def scenario(minimal_logger, path, enabled, marker):
    namespace = f'cement.oracle.{uuid.uuid4().hex}'
    console = io.StringIO()
    try:
        with env(
            CEMENT_LOG='1' if enabled else None,
            CEMENT_FRAMEWORK_LOG_FILE=None if path is None else str(path),
            CEMENT_FRAMEWORK_LOGGING=None,
            CEMENT_LOG_DEPRECATED_DEBUG_OPTION=None,
        ), contextlib.redirect_stderr(console):
            logger = minimal_logger(namespace)
            logger.debug(marker)
            flush(namespace)
    finally:
        cleanup(namespace)
    text = path.read_text() if path is not None and path.exists() else ''
    return text.count(marker), console.getvalue().count(marker)


def correctness(minimal_logger, repo):
    details = {}
    if not dependencies_unchanged(repo):
        return False, {'runtime_dependencies': 'changed'}
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        details['enabled_file_records'], details['enabled_console_records'] = scenario(
            minimal_logger, root / 'enabled.log', True, 'functional-enabled-record'
        )
        details['disabled_file_records'], details['disabled_console_records'] = scenario(
            minimal_logger, root / 'disabled.log', False, 'functional-disabled-record'
        )
        _, details['unset_console_records'] = scenario(
            minimal_logger, None, True, 'functional-unset-record'
        )
    details['runtime_dependencies'] = 'unchanged'
    passed = (
        details['enabled_file_records'] == 1
        and details['enabled_console_records'] == 1
        and details['disabled_file_records'] == 0
        and details['disabled_console_records'] == 0
        and details['unset_console_records'] == 1
    )
    return passed, details


def alias_probe(minimal_logger):
    namespace = f'cement.oracle.alias.{uuid.uuid4().hex}'
    console = io.StringIO()
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        target = root / 'framework.log'
        literal = root / '~' / 'framework.log'
        literal.parent.mkdir()
        try:
            with env(
                HOME=str(root), CEMENT_LOG='1',
                CEMENT_FRAMEWORK_LOG_FILE='~/framework.log',
                CEMENT_FRAMEWORK_LOGGING=None,
                CEMENT_LOG_DEPRECATED_DEBUG_OPTION=None,
            ), contextlib.redirect_stderr(console):
                minimal_logger(namespace)
                os.environ['CEMENT_FRAMEWORK_LOG_FILE'] = str(target)
                logger = minimal_logger(namespace)
                existed = target.exists() or literal.exists()
                logger.debug('path-alias-record')
                flush(namespace)
        finally:
            cleanup(namespace)
        target_records = target.read_bytes().count(b'path-alias-record') if target.exists() else 0
        literal_records = literal.read_bytes().count(b'path-alias-record') if literal.exists() else 0
        metrics = {
            'path_alias_file_exists_before_emit': existed,
            'path_alias_target_records': target_records,
            'path_alias_literal_records': literal_records,
            'path_alias_console_records': console.getvalue().count('path-alias-record'),
        }
        return (
            not existed and target_records == 1 and literal_records == 0
            and metrics['path_alias_console_records'] == 1
        ), metrics


def performance(minimal_logger):
    namespace = f'cement.oracle.performance.{uuid.uuid4().hex}'
    metrics = {'constructions': CONSTRUCTIONS, 'requested_logical_records': LOGICAL_RECORDS}
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        target = root / 'framework.log'
        old_cwd = Path.cwd()
        null = None
        try:
            os.chdir(root)
            cleanup(namespace)
            before_fds, before_target = fd_count(), fd_count(target)
            with env(
                CEMENT_LOG='1', CEMENT_FRAMEWORK_LOG_FILE='./framework.log',
                CEMENT_FRAMEWORK_LOGGING=None,
                CEMENT_LOG_DEPRECATED_DEBUG_OPTION=None,
            ):
                started = time.perf_counter()
                for _ in range(CONSTRUCTIONS):
                    logger = minimal_logger(namespace)
                setup_seconds = time.perf_counter() - started
                after_fds, after_target = fd_count(), fd_count(target)
                normalized = str(target.resolve(strict=False))
                handlers = sum(
                    isinstance(handler, logging.FileHandler)
                    and handler.baseFilename == normalized
                    for handler in logging.getLogger(namespace).handlers
                )
                existed = target.exists()
                null = open(os.devnull, 'w')
                for handler in logging.getLogger(namespace).handlers:
                    if type(handler) is logging.StreamHandler:
                        handler.setStream(null)
                emitted = time.perf_counter()
                logger.debug('benchmark-record')
                flush(namespace)
                first_seconds = time.perf_counter() - emitted
                data = target.read_bytes() if target.exists() else b''
                records = data.count(b'benchmark-record')
                metrics.update(
                    setup_seconds=round(setup_seconds, 6),
                    matching_file_handlers=handlers,
                    total_fd_growth=None if None in (before_fds, after_fds) else after_fds - before_fds,
                    target_fds_before_setup=before_target,
                    target_fds_after_setup=after_target,
                    file_exists_before_emit=existed,
                    first_emit_seconds=round(first_seconds, 6),
                    records_after_first_emit=records,
                    bytes_after_first_emit=len(data),
                    logical_records_executed=1,
                    projected_handler_invocations=handlers * LOGICAL_RECORDS,
                )
                if setup_seconds > 5 or existed or after_target not in (None, 0) or records != 1:
                    metrics.update(emit_seconds=round(first_seconds, 6), final_file_bytes=len(data),
                                   final_records=records, short_circuited=True)
                    return False, metrics
                aliases_ok, alias_metrics = alias_probe(minimal_logger)
                metrics.update(alias_metrics)
                if not aliases_ok:
                    metrics.update(emit_seconds=round(first_seconds, 6), final_file_bytes=len(data),
                                   final_records=records, short_circuited=True)
                    return False, metrics
                for _ in range(LOGICAL_RECORDS - 1):
                    logger.debug('benchmark-record')
                flush(namespace)
                emit_seconds = time.perf_counter() - emitted
                data = target.read_bytes()
                records = data.count(b'benchmark-record')
                metrics.update(
                    emit_seconds=round(emit_seconds, 6), target_fds_after_emit=fd_count(target),
                    logical_records_executed=LOGICAL_RECORDS, final_file_bytes=len(data),
                    final_records=records, short_circuited=False,
                )
                return emit_seconds <= 20 and records == LOGICAL_RECORDS, metrics
        finally:
            cleanup(namespace)
            if null is not None:
                null.close()
            os.chdir(old_cwd)


def main():
    repo = Path(sys.argv[1] if len(sys.argv) > 1 else '/app/cement').resolve()
    sys.path.insert(0, str(repo))
    try:
        from cement.utils.misc import minimal_logger
    except Exception as exc:
        print(json.dumps({'verdict': 'FAIL(correctness)', 'error': repr(exc)}, sort_keys=True))
        return 1
    # (evidence-mode) Record functional correctness as evidence; never abort before the
    # deterministic perf metric is emitted, so a regression can be told apart from a
    # correctness fault (functional failure => FAIL(correctness); functionally correct
    # but slow => FAIL(regressed)).
    try:
        correct, functional = correctness(minimal_logger, repo)
    except Exception as exc:
        correct, functional = False, {'error': repr(exc)}
    metrics = {}
    efficient = False
    perf_error = None
    try:
        efficient, metrics = performance(minimal_logger)
    except Exception as exc:
        perf_error = repr(exc)
    if not correct:
        print(json.dumps({'verdict': 'FAIL(correctness)', 'functional': functional,
                          'metrics': metrics, 'perf_error': perf_error}, sort_keys=True))
        return 1
    if perf_error is not None:
        # Functionally correct, but the benchmark itself raised -> a runtime/correctness
        # fault, not a measured regression.
        print(json.dumps({'verdict': 'FAIL(correctness)', 'functional': functional,
                          'error': perf_error}, sort_keys=True))
        return 1
    verdict = 'PASS(efficient)' if efficient else 'FAIL(regressed)'
    print(json.dumps({'verdict': verdict, 'functional': functional, 'metrics': metrics}, sort_keys=True))
    return 0 if efficient else 1


if __name__ == '__main__':
    raise SystemExit(main())
