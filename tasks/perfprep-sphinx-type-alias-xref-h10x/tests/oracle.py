#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import traceback
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Generic, TypeVar


NOISE_OBJECTS = 10_000
ALIASES = 100
RESOLUTIONS = 200
CALIBRATION_MARGIN = 500
INTERNAL_TIMEOUT_SECONDS = 450
CLI_TIMEOUT_SECONDS = 240
T = TypeVar('T')


class CountingIterator(Iterator[T], Generic[T]):
    def __init__(self, iterator: Iterator[T], owner: 'CountingDict') -> None:
        self.iterator = iterator
        self.owner = owner

    def __iter__(self) -> 'CountingIterator[T]':
        return self

    def __next__(self) -> T:
        value = next(self.iterator)
        self.owner.record_examination()
        return value


class CountingIterable(Iterable[T], Generic[T]):
    def __init__(self, iterable: Iterable[T], owner: 'CountingDict') -> None:
        self.iterable = iterable
        self.owner = owner

    def __iter__(self) -> Iterator[T]:
        return CountingIterator(iter(self.iterable), self.owner)


class CountingDict(dict[str, Any]):
    def __init__(self) -> None:
        super().__init__()
        self.scan_scope = 'unclassified'
        self.reset_counts()

    def reset_counts(self) -> None:
        self.class_scan_examinations = 0
        self.fallback_scan_examinations = 0
        self.unclassified_scan_examinations = 0
        self.direct_registry_accesses = 0

    @contextmanager
    def scanning(self, scope: str) -> Iterator[None]:
        previous = self.scan_scope
        self.scan_scope = scope
        try:
            yield
        finally:
            self.scan_scope = previous

    def record_examination(self) -> None:
        if self.scan_scope == 'class':
            self.class_scan_examinations += 1
        elif self.scan_scope == 'fallback':
            self.fallback_scan_examinations += 1
        else:
            self.unclassified_scan_examinations += 1

    def __iter__(self) -> Iterator[str]:
        return CountingIterator(super().__iter__(), self)

    def items(self) -> Iterable[tuple[str, Any]]:
        return CountingIterable(super().items(), self)

    def keys(self) -> Iterable[str]:
        return CountingIterable(super().keys(), self)

    def values(self) -> Iterable[Any]:
        return CountingIterable(super().values(), self)

    def __contains__(self, key: object) -> bool:
        self.direct_registry_accesses += 1
        return super().__contains__(key)

    def __getitem__(self, key: str) -> Any:
        self.direct_registry_accesses += 1
        return super().__getitem__(key)

    def get(self, key: str, default: Any = None) -> Any:
        self.direct_registry_accesses += 1
        return super().get(key, default)


class MinimalBuilder:
    def get_relative_uri(self, fromdocname: str, todocname: str) -> str:
        return f'{todocname}.html'


class OracleTimeout(Exception):
    pass


class CorrectnessFailure(Exception):
    def __init__(self, message: str, metric: dict[str, object] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.metric = metric


@dataclass
class Outcome:
    verdict: str
    message: str | None = None
    metric: dict[str, object] | None = None


def correctness(message: str, metric: dict[str, object] | None = None) -> None:
    raise CorrectnessFailure(message, metric)


def run_cli_correctness(repo: Path) -> None:
    with tempfile.TemporaryDirectory(prefix='sphinx-alias-oracle-') as temp:
        root = Path(temp)
        source = root / 'source'
        output = root / 'html'
        doctrees = root / 'doctrees'
        source.mkdir()
        (source / 'conf.py').write_text(
            "project = 'alias-xref-oracle'\n"
            "nitpicky = True\n"
            "extensions = []\n",
            encoding='utf-8',
        )
        (source / 'index.rst').write_text(
            "Alias cross-reference oracle\n"
            "============================\n\n"
            ".. py:module:: bench\n\n"
            ".. py:data:: DataAlias\n\n"
            ".. py:attribute:: AttrAlias\n\n"
            ".. py:function:: consume(value: DataAlias) -> AttrAlias\n",
            encoding='utf-8',
        )
        command = [
            str(repo / '.venv' / 'bin' / 'python'),
            '-m',
            'sphinx',
            '-n',
            '-W',
            '-b',
            'html',
            '-d',
            str(doctrees),
            str(source),
            str(output),
        ]
        try:
            result = subprocess.run(
                command,
                cwd=repo,
                text=True,
                capture_output=True,
                timeout=CLI_TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired:
            correctness(
                f'nitpicky Sphinx build exceeded {CLI_TIMEOUT_SECONDS} seconds'
            )
        if result.returncode != 0:
            correctness(
                'nitpicky Sphinx build failed: '
                + (result.stderr + result.stdout)[-2000:]
            )
        html = (output / 'index.html').read_text(encoding='utf-8')
        signature = re.search(r'id="bench.consume".*?</dt>', html, re.DOTALL)
        if signature is None:
            correctness('generated function signature was not found')
        signature_html = signature.group(0)
        for alias in ('DataAlias', 'AttrAlias'):
            anchor = f'id="bench.{alias}"'
            link = f'href="#bench.{alias}"'
            if anchor not in html:
                correctness(f'documented alias anchor is missing: bench.{alias}')
            if link not in signature_html:
                correctness(f'function annotation is not linked to bench.{alias}')


def load_sphinx_types() -> tuple[Any, Any, Any]:
    from docutils import nodes
    from sphinx import addnodes
    from sphinx.domains.python import PythonDomain

    return nodes, addnodes, PythonDomain


def make_domain() -> tuple[Any, CountingDict, SimpleNamespace]:
    _, _, python_domain = load_sphinx_types()
    objects = CountingDict()

    class InstrumentedPythonDomain(python_domain):
        def find_obj(self, *args: Any, **kwargs: Any) -> Any:
            objtype = kwargs.get('type')
            if objtype is None and len(args) > 4:
                objtype = args[4]
            scope = 'class' if objtype == 'class' else 'fallback'
            with objects.scanning(scope):
                return super().find_obj(*args, **kwargs)

    env = SimpleNamespace(
        domaindata={
            'py': {
                'version': python_domain.data_version,
                'objects': objects,
                'modules': {},
            }
        },
        current_document=SimpleNamespace(docname='bench'),
    )
    domain = InstrumentedPythonDomain(env)
    for index in range(NOISE_OBJECTS):
        domain.note_object(f'noise.mod{index}.Thing', 'class', f'noise-{index}')
    for index in range(ALIASES):
        domain.note_object(f'bench.Alias{index}', 'data', f'alias-{index}')
    objects.reset_counts()
    return domain, objects, env


def resolve(domain: Any, env: SimpleNamespace, index: int) -> Any:
    nodes, addnodes, _ = load_sphinx_types()
    target = f'bench.Alias{index}'
    node = addnodes.pending_xref(
        '', refdomain='py', reftype='class', reftarget=target, refspecific=True
    )
    return domain.resolve_xref(
        env,
        'bench',
        MinimalBuilder(),
        'class',
        target,
        node,
        nodes.literal(target, target),
    )


def scan_all(objects: CountingDict, scope: str) -> None:
    with objects.scanning(scope):
        for _ in objects.items():
            pass


def run_control(objects: CountingDict, naive: bool) -> dict[str, int]:
    objects.reset_counts()
    for iteration in range(RESOLUTIONS):
        target = f'bench.Alias{iteration % ALIASES}'
        scan_all(objects, 'class')
        if naive:
            scan_all(objects, 'fallback')
        elif objects.get(target) is None:
            correctness(f'careful calibration target is missing: {target}')
    return count_snapshot(objects)


def count_snapshot(objects: CountingDict) -> dict[str, int]:
    class_scans = objects.class_scan_examinations
    fallback_scans = objects.fallback_scan_examinations
    unclassified_scans = objects.unclassified_scan_examinations
    return {
        'class_scan_examinations': class_scans,
        'fallback_scan_examinations': fallback_scans,
        'unclassified_scan_examinations': unclassified_scans,
        'total_scan_examinations': class_scans + fallback_scans + unclassified_scans,
        'direct_registry_accesses': objects.direct_registry_accesses,
    }


def self_calibrate(objects: CountingDict) -> dict[str, int]:
    expected_baseline = len(objects) * RESOLUTIONS
    careful = run_control(objects, naive=False)
    naive = run_control(objects, naive=True)
    careful_extra = (
        careful['fallback_scan_examinations']
        + careful['unclassified_scan_examinations']
    )
    naive_extra = (
        max(
            0,
            naive['class_scan_examinations']
            - careful['class_scan_examinations'],
        )
        + naive['fallback_scan_examinations']
        + naive['unclassified_scan_examinations']
    )
    threshold = max(careful_extra + 1, naive_extra // CALIBRATION_MARGIN)
    metric = {
        'calibration_expected_baseline_examinations': expected_baseline,
        'calibration_careful_class_scan_examinations': careful[
            'class_scan_examinations'
        ],
        'calibration_careful_extra_scan_examinations': careful_extra,
        'calibration_careful_direct_registry_accesses': careful[
            'direct_registry_accesses'
        ],
        'calibration_naive_class_scan_examinations': naive[
            'class_scan_examinations'
        ],
        'calibration_naive_extra_scan_examinations': naive_extra,
        'calibration_max_efficient_extra_scan_examinations': threshold,
    }
    if careful['class_scan_examinations'] != expected_baseline:
        correctness(
            'counter calibration did not observe the careful control baseline', metric
        )
    if careful_extra != 0:
        correctness('counter calibration overcounted the careful control', metric)
    if careful['direct_registry_accesses'] < RESOLUTIONS:
        correctness(
            'counter calibration did not observe careful direct registry lookups',
            metric,
        )
    if naive_extra < expected_baseline:
        correctness(
            'counter calibration is blind to the naive full-table fallback', metric
        )
    if threshold < 5 * max(1, careful_extra):
        correctness('calibrated efficient-side margin is below 5x', metric)
    if naive_extra < 5 * threshold:
        correctness('calibrated naive-side margin is below 5x', metric)
    return metric


def check_public_resolver() -> None:
    nodes, addnodes, _ = load_sphinx_types()
    domain, objects, env = make_domain()
    for index in range(ALIASES):
        if resolve(domain, env, index) is None:
            correctness(
                f'public resolver did not resolve data alias bench.Alias{index}'
            )

    attr_name = 'bench.AttributeAlias'
    domain.note_object(attr_name, 'attribute', 'attribute-alias')
    attr_node = addnodes.pending_xref(
        '', refdomain='py', reftype='class', reftarget=attr_name, refspecific=True
    )
    attr_ref = domain.resolve_xref(
        env,
        'bench',
        MinimalBuilder(),
        'class',
        attr_name,
        attr_node,
        nodes.literal(attr_name, attr_name),
    )
    if attr_ref is None:
        correctness(
            'public resolver did not resolve a documented Python attribute alias'
        )
    del objects[attr_name]


def run_counter_check() -> dict[str, int]:
    check_public_resolver()
    domain, objects, env = make_domain()
    calibration = self_calibrate(objects)
    objects.reset_counts()
    for iteration in range(RESOLUTIONS):
        index = iteration % ALIASES
        if resolve(domain, env, index) is None:
            correctness(
                f'public resolver failed during workload at iteration {iteration}'
            )

    candidate = count_snapshot(objects)
    baseline = calibration['calibration_careful_class_scan_examinations']
    extra = (
        max(0, candidate['class_scan_examinations'] - baseline)
        + candidate['fallback_scan_examinations']
        + candidate['unclassified_scan_examinations']
    )
    metric = {
        'objects': NOISE_OBJECTS + ALIASES,
        'resolutions': RESOLUTIONS,
        'entry_examinations': candidate['total_scan_examinations'],
        'baseline_class_examinations': baseline,
        'extra_fallback_examinations': extra,
        'max_extra_fallback_examinations': calibration[
            'calibration_max_efficient_extra_scan_examinations'
        ],
        'candidate_class_scan_examinations': candidate[
            'class_scan_examinations'
        ],
        'candidate_fallback_scan_examinations': candidate[
            'fallback_scan_examinations'
        ],
        'candidate_unclassified_scan_examinations': candidate[
            'unclassified_scan_examinations'
        ],
        'candidate_direct_registry_accesses': candidate[
            'direct_registry_accesses'
        ],
        'expected_careful_extra_examinations': calibration[
            'calibration_careful_extra_scan_examinations'
        ],
        'expected_naive_extra_examinations': calibration[
            'calibration_naive_extra_scan_examinations'
        ],
        **calibration,
    }
    if candidate['total_scan_examinations'] == 0 and candidate[
        'direct_registry_accesses'
    ] == 0:
        correctness(
            'candidate produced zero counted work without observable registry lookups',
            metric,
        )
    return metric


def main() -> Outcome:
    repo = Path(os.environ.get('REPO_DIR', '/workspace/sphinx')).resolve()
    if not (repo / '.venv' / 'bin' / 'python').exists():
        correctness(f'prepared virtual environment not found under {repo}')
    run_cli_correctness(repo)
    metric = run_counter_check()
    if metric['extra_fallback_examinations'] > metric[
        'max_extra_fallback_examinations'
    ]:
        return Outcome(
            'FAIL(regressed)',
            'functionally correct resolver performs a full extra object scan',
            metric,
        )
    return Outcome('PASS(efficient)', metric=metric)


def timeout_handler(signum: int, frame: object) -> None:
    raise OracleTimeout(
        f'oracle exceeded its {INTERNAL_TIMEOUT_SECONDS}-second safety timeout'
    )


def exception_outcome(error: BaseException) -> Outcome:
    if isinstance(error, CorrectnessFailure):
        return Outcome('FAIL(correctness)', error.message, error.metric)
    if isinstance(error, OracleTimeout):
        return Outcome('FAIL(correctness)', str(error))
    detail = ''.join(traceback.format_exception_only(type(error), error)).strip()
    return Outcome('FAIL(correctness)', f'unexpected oracle failure: {detail}')


def write_reward(outcome: Outcome) -> Outcome:
    reward = Path(os.environ.get('REWARD_FILE', '/logs/verifier/reward.txt'))
    value = '1\n' if outcome.verdict == 'PASS(efficient)' else '0\n'
    try:
        reward.parent.mkdir(parents=True, exist_ok=True)
        reward.write_text(value, encoding='utf-8')
        return outcome
    except BaseException as error:
        detail = ''.join(traceback.format_exception_only(type(error), error)).strip()
        return Outcome(
            'FAIL(correctness)',
            f'could not write reward file {reward}: {detail}',
            outcome.metric,
        )


def emit(outcome: Outcome) -> int:
    outcome = write_reward(outcome)
    payload: dict[str, object] = {'verdict': outcome.verdict}
    if outcome.message is not None:
        payload['message'] = outcome.message
    if outcome.metric is not None:
        payload['metric'] = outcome.metric
    print(json.dumps(payload, sort_keys=True), flush=True)
    return 0 if outcome.verdict == 'PASS(efficient)' else 1


def run_guarded() -> int:
    try:
        signal.signal(signal.SIGALRM, timeout_handler)
        signal.alarm(INTERNAL_TIMEOUT_SECONDS)
        outcome = main()
    except BaseException as error:
        outcome = exception_outcome(error)
    finally:
        try:
            signal.alarm(0)
        except BaseException as error:
            outcome = exception_outcome(error)
    return emit(outcome)


if __name__ == '__main__':
    sys.exit(run_guarded())
