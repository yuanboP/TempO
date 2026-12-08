#!/usr/bin/env python3
"""Evidence-mode oracle for Cement ext.generate typed-variables perf-prep.

Decoded from the original base85+zlib-packed oracle and converted to evidence mode:
- Functional checks NEVER abort before the deterministic perf metric is emitted; each
  failure is recorded as evidence (functional_notes) and scoring always continues to the
  benchmark.
- Comparisons are shape-tolerant (whitespace-normalized, boolean casing folded) so a
  functionally-correct-but-differently-rendered solution is not misflagged.
- Verdict labels: any recorded functional failure => FAIL(correctness); functionally
  correct but the dependency resolver repeats work (>=3M python calls or >=5s median)
  => FAIL(regressed); otherwise PASS(efficient). Hard runtime faults => FAIL(correctness).
"""
from __future__ import annotations

import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

REPO = Path(os.environ.get('CEMENT_REPO', os.getcwd())).resolve()
ISSUE_TESTS = [
    'tests/ext/test_ext_generate.py::test_generate_features_enabled',
    'tests/ext/test_ext_generate.py::test_generate_features_disabled',
    'tests/ext/test_ext_generate.py::test_generate_features_minimal',
    'tests/ext/test_ext_generate.py::test_generate_boolean_prompt_no',
    'tests/ext/test_ext_generate.py::test_generate_boolean_case_is_string_only',
]

FUNCTIONAL_NOTES: list[str] = []


def note(message: str) -> None:
    """Record a functional-correctness failure as evidence without aborting."""
    FUNCTIONAL_NOTES.append(message)


def normalize(rendered: str) -> str:
    """Shape-tolerant: trim each pipe field and fold boolean casing."""
    fields = []
    for token in rendered.split('|'):
        stripped = token.strip()
        low = stripped.lower()
        fields.append(low if low in ('true', 'false') else stripped)
    return '|'.join(fields)


def import_app():
    sys.path.insert(0, str(REPO))
    from cement import Controller, TestApp

    class GenerateBase(Controller):
        class Meta:
            label = 'base'

    class OracleGenerateApp(TestApp):
        class Meta:
            extensions = ['jinja2', 'yaml', 'generate', 'alarm']
            template_handler = 'jinja2'
            template_module = 'tests.data.templates'
            handlers = [GenerateBase]

    return OracleGenerateApp


def run_issue_tests() -> None:
    command = [
        sys.executable, '-m', 'pytest', '-q', '--override-ini', 'addopts=',
        *ISSUE_TESTS,
    ]
    try:
        result = subprocess.run(
            command, cwd=REPO, text=True, capture_output=True, timeout=120)
    except Exception as exc:  # noqa: BLE001 - record, never abort
        note(f'issue #782 focused tests could not run: {exc!r}')
        return
    if result.returncode:
        tail = '\n'.join((result.stdout + result.stderr).splitlines()[-30:])
        note(f'issue #782 focused tests failed:\n{tail}')


def write_template(label: str, config: str, files: dict[str, str]) -> Path:
    root = REPO / 'tests' / 'data' / 'templates' / 'generate' / label
    shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True)
    (root / '.generate.yml').write_text(config)
    for relative, content in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    return root


def generate(app_type, label: str, destination: Path) -> None:
    command_label = label.replace('_', '-')
    with app_type(argv=['generate', command_label, str(destination), '--defaults']) as app:
        app.run()


def assert_value_error(app_type, label: str, config: str) -> None:
    root = write_template(label, config, {'take-me': 'placeholder'})
    try:
        with tempfile.TemporaryDirectory() as destination:
            try:
                generate(app_type, label, Path(destination))
            except ValueError:
                return
            except Exception as exc:  # noqa: BLE001
                note(f'{label} raised {type(exc).__name__}, expected ValueError')
                return
            note(f'{label} did not raise ValueError')
    finally:
        shutil.rmtree(root, ignore_errors=True)


def run_functional_checks(app_type) -> None:
    label = 'oracle782'
    config = r'''---
exclude: []
ignore: []
features:
  - name: legacy_must_be_ignored
    requires: [does_not_exist]
    enabled:
      ignore: ['.*must-stay.*']
variables:
  - name: dependent_first
    type: boolean
    prompt: false
    default: true
    requires: [later_true]
    extend:
      - when: true
        variables:
          - name: dependent_nested
            prompt: false
            default: reached
  - name: flavor
    type: choice
    prompt: false
    choices: [vanilla, chocolate, strawberry]
    default: chocolate
    extend:
      - when: [chocolate, strawberry]
        exclude: ['.*exclude-me.*']
      - when: chocolate
        ignore: ['.*ignore-me.*']
      - when: [vanilla, chocolate]
        variables:
          - name: nested_0
            type: boolean
            prompt: false
            default: true
            extend:
              - when: true
                variables:
                  - name: nested_1
                    prompt: false
                    default: depth-first
      - when: vanilla
        ignore: ['.*must-stay.*']
  - name: project_name
    type: string
    prompt: false
    default: AlphaBeta
    case: lower
    validate: '^[a-z]+$'
    extend:
      - when: '/^alpha/'
        variables:
          - name: regex_nested
            prompt: false
            default: regex-hit
  - name: mapped
    type: boolean
    prompt: false
    default: true
    requires:
      flavor: [chocolate, strawberry]
      project_name: '/^alpha/'
  - name: scalar_mapped
    type: boolean
    prompt: false
    default: true
    requires:
      flavor: chocolate
  - name: gated
    type: boolean
    prompt: false
    default: true
    requires:
      later_false: true
    extend:
      - when: true
        ignore: ['.*must-stay.*']
  - name: later_false
    type: boolean
    prompt: false
    default: false
  - name: later_true
    type: boolean
    prompt: false
    default: true
'''
    files = {
        'take-me': (
            '{{ dependent_first }}|{{ dependent_nested }}|{{ flavor }}|'
            '{{ project_name }}|{{ mapped }}|{{ scalar_mapped }}|'
            '{{ gated }}|{{ later_false }}|{{ nested_0 }}|{{ nested_1 }}|'
            '{{ regex_nested }}'),
        'exclude-me': '{{ project_name }}',
        'ignore-me': 'must not be copied',
        'must-stay': 'legacy and gated extends must not remove this',
    }
    root = write_template(label, config, files)
    try:
        with tempfile.TemporaryDirectory() as destination_text:
            destination = Path(destination_text)
            try:
                generate(app_type, label, destination)
            except Exception as exc:  # noqa: BLE001
                note(f'functional generation raised {type(exc).__name__}: {exc}')
                return
            rendered = (destination / 'take-me').read_text()
            expected = (
                'True|reached|chocolate|alphabeta|True|True|True|False|'
                'True|depth-first|regex-hit')
            if normalize(rendered) != normalize(expected):
                note(f'typed/requires/extend rendering mismatch: {rendered!r}')
            if not (destination / 'exclude-me').exists():
                note('matching exclude rule removed its file')
            elif (destination / 'exclude-me').read_text().strip() != '{{ project_name }}':
                note('matching exclude rule did not preserve raw text')
            if (destination / 'ignore-me').exists():
                note('matching ignore rule did not remove its file')
            if not (destination / 'must-stay').exists():
                note('legacy features or gated/nonmatching extend rule fired')
    finally:
        shutil.rmtree(root, ignore_errors=True)

    assert_value_error(
        app_type,
        'oracle782_unknown',
        '''variables:\n  - name: x\n    type: boolean\n    default: true\n    requires: [missing]\n''')
    assert_value_error(
        app_type,
        'oracle782_bad_choice',
        '''variables:\n  - name: x\n    type: choice\n    choices: [a, b]\n    default: c\n''')
    assert_value_error(
        app_type,
        'oracle782_bad_boolean',
        '''variables:\n  - name: x\n    type: boolean\n    default: true\n    validate: .+\n''')


def benchmark_config() -> str:
    variables: list[dict[str, Any]] = []
    for level in range(11, -1, -1):
        for index in range(80):
            variable: dict[str, Any] = {
                'name': f'v_{level}_{index}',
                'type': 'boolean',
                'prompt': False,
                'default': True,
            }
            if level > 0:
                variable['requires'] = [
                    f'v_{level - 1}_{index}',
                    f'v_{level - 1}_{(index + 1) % 80}',
                ]
            if level == 11 and index < 8:
                nested: dict[str, Any] | None = None
                for depth in range(4, -1, -1):
                    current: dict[str, Any] = {
                        'name': f'nested_{index}_{depth}',
                        'type': 'boolean',
                        'prompt': False,
                        'default': True,
                    }
                    if nested is not None:
                        current['extend'] = [
                            {'when': True, 'variables': [nested]}]
                    nested = current
                variable['extend'] = [{'when': True, 'variables': [nested]}]
            variables.append(variable)
    if len(variables) != 960:
        raise AssertionError(len(variables))
    import yaml
    return yaml.safe_dump({'variables': variables}, sort_keys=False)


def profile_run(app_type, label: str) -> tuple[int, float, str]:
    call_count = 0

    def profiler(frame, event, arg):
        nonlocal call_count
        if event == 'call':
            call_count += 1
        return profiler

    with tempfile.TemporaryDirectory() as destination_text:
        destination = Path(destination_text)
        started = time.perf_counter()
        sys.setprofile(profiler)
        try:
            generate(app_type, label, destination)
        finally:
            sys.setprofile(None)
        elapsed = time.perf_counter() - started
        rendered = (destination / 'take-me').read_text()
    return call_count, elapsed, rendered


def timed_run(app_type, label: str) -> tuple[float, str]:
    with tempfile.TemporaryDirectory() as destination_text:
        destination = Path(destination_text)
        started = time.perf_counter()
        generate(app_type, label, destination)
        elapsed = time.perf_counter() - started
        rendered = (destination / 'take-me').read_text()
    return elapsed, rendered


def run_performance(app_type) -> dict[str, Any]:
    label = 'bench1000'
    root = write_template(
        label,
        benchmark_config(),
        {'take-me': '{{ v_0_0 }}|{{ v_11_0 }}|{{ nested_0_4 }}'},
    )
    expected = 'True|True|True'
    try:
        _, warm_rendered = timed_run(app_type, label)
        if normalize(warm_rendered) != normalize(expected):
            note(f'benchmark warm-up rendered {warm_rendered!r}')
        samples = []
        for _ in range(5):
            elapsed, rendered = timed_run(app_type, label)
            if normalize(rendered) != normalize(expected):
                note(f'benchmark rendered {rendered!r}')
            samples.append(elapsed)
        calls, profiled_seconds, rendered = profile_run(app_type, label)
        if normalize(rendered) != normalize(expected):
            note(f'profiled benchmark rendered {rendered!r}')
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return {
        'python_calls': calls,
        'median_seconds': round(statistics.median(samples), 6),
        'timed_seconds': [round(value, 6) for value in samples],
        'profiled_seconds': round(profiled_seconds, 6),
        'definitions': 1000,
    }


def emit(verdict: str, detail: str, metric: dict[str, Any] | None = None) -> int:
    payload: dict[str, Any] = {'verdict': verdict, 'detail': detail}
    if FUNCTIONAL_NOTES:
        payload['functional_notes'] = FUNCTIONAL_NOTES
    if metric is not None:
        payload['metric'] = metric
    print(json.dumps(payload, sort_keys=True))
    return 0 if verdict == 'PASS(efficient)' else 1


def main() -> int:
    os.chdir(REPO)
    try:
        app_type = import_app()
    except Exception as exc:  # noqa: BLE001
        return emit('FAIL(correctness)', f'could not import cement app: {exc!r}')

    # (evidence-mode) All functional checks record evidence and never abort; the perf
    # metric below is ALWAYS measured and emitted.
    run_issue_tests()
    try:
        run_functional_checks(app_type)
    except Exception as exc:  # noqa: BLE001
        note(f'functional checks raised: {exc!r}')

    try:
        metric = run_performance(app_type)
    except Exception as exc:  # noqa: BLE001
        return emit('FAIL(correctness)', f'benchmark could not run: {exc!r}')

    if FUNCTIONAL_NOTES:
        return emit('FAIL(correctness)',
                    'functional evidence recorded; see functional_notes', metric)

    efficient = metric['python_calls'] < 3_000_000 and metric['median_seconds'] < 5.0
    if not efficient:
        return emit('FAIL(regressed)',
                    'functionality passed but dependency resolution repeats work', metric)
    return emit('PASS(efficient)', 'correctness and performance gates passed', metric)


if __name__ == '__main__':
    raise SystemExit(main())
