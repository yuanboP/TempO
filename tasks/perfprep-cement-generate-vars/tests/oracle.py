#!/usr/bin/env python3
"""Evidence-mode oracle for Cement ext.generate typed variables."""
from __future__ import annotations

import json
import os
import shutil
import signal
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

REPO: Path
FUNCTIONAL_NOTES: list[str] = []
MAX_EFFICIENT_CALLS = 8_500_000
EXPECTED_CAREFUL_CALLS = 1_700_000
EXPECTED_NAIVE_CALLS = 60_000_000
CALIBRATION_ITERATIONS = 4096
CALIBRATION_CAREFUL_MAX = 4
PROCESS_TIMEOUT_SECONDS = 420
PERFORMANCE_TIMEOUT_SECONDS = 90


class OracleTimeout(Exception):
    pass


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


def generate(app_type, label: str, destination: Path, defaults: bool = True) -> None:
    command_label = label.replace('_', '-')
    argv = ['generate', command_label, str(destination)]
    if defaults:
        argv.append('--defaults')
    with app_type(argv=argv) as app:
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
  - name: regex_mapped
    type: boolean
    prompt: false
    default: true
    requires:
      project_name: {regex: '^alpha'}
  - name: mapped_choice
    type: choice
    prompt: false
    choices:
      - {value: blue, prompt: Blue label}
      - {value: green}
    default: blue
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
            '{{ regex_mapped }}|{{ mapped_choice }}|{{ gated }}|'
            '{{ later_false }}|{{ nested_0 }}|{{ nested_1 }}|'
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
                'True|reached|chocolate|alphabeta|True|True|True|blue|'
                'True|False|True|depth-first|regex-hit')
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
    invalid_configs = [
        ('oracle782_bad_boolean',
         '''variables:\n  - name: x\n    type: boolean\n    default: true\n    validate: .+\n'''),
        ('oracle782_bad_type',
         '''variables:\n  - name: x\n    type: number\n    default: 1\n'''),
        ('oracle782_bad_requires',
         '''variables:\n  - name: x\n    default: x\n    requires: later\n'''),
        ('oracle782_bad_extend',
         '''variables:\n  - name: x\n    default: x\n    extend: {when: x}\n'''),
        ('oracle782_bad_bool_default',
         '''variables:\n  - name: x\n    type: boolean\n    default: "true"\n'''),
        ('oracle782_bad_string_default',
         '''variables:\n  - name: x\n    default: true\n'''),
        ('oracle782_empty_choice',
         '''variables:\n  - name: x\n    type: choice\n    choices: []\n'''),
        ('oracle782_choice_mapping',
         '''variables:\n  - name: x\n    type: choice\n    choices: [{prompt: Missing value}]\n'''),
        ('oracle782_bool_case',
         '''variables:\n  - name: x\n    type: boolean\n    default: true\n    case: lower\n'''),
    ]
    for invalid_label, invalid_config in invalid_configs:
        assert_value_error(app_type, invalid_label, invalid_config)

    run_interactive_boolean_check(app_type)


def run_interactive_boolean_check(app_type) -> None:
    from cement import shell

    label = 'oracle782_boolean_prompt'
    config = '''variables:\n  - name: enabled\n    type: boolean\n    prompt: Enable it\n    default: true\n'''
    root = write_template(label, config, {'take-me': '{{ enabled }}'})
    original_prompt = shell.Prompt.prompt
    try:
        for answer, expected in [('no', 'False'), ('yes', 'True')]:
            shell.Prompt.prompt = lambda self, value=answer: value
            with tempfile.TemporaryDirectory() as destination_text:
                destination = Path(destination_text)
                try:
                    generate(app_type, label, destination, defaults=False)
                    rendered = (destination / 'take-me').read_text()
                except Exception as exc:  # noqa: BLE001
                    note(f'boolean prompt {answer!r} raised {type(exc).__name__}: {exc}')
                    continue
                if normalize(rendered) != normalize(expected):
                    note(f'boolean prompt {answer!r} rendered {rendered!r}')
    finally:
        shell.Prompt.prompt = original_prompt
        shutil.rmtree(root, ignore_errors=True)


def benchmark_config() -> str:
    variables: list[dict[str, Any]] = []
    levels = 17
    width = 60
    for level in range(levels - 1, -1, -1):
        for index in range(width):
            variable: dict[str, Any] = {
                'name': f'v_{level}_{index}',
                'type': 'boolean',
                'prompt': False,
                'default': True,
            }
            if level > 0:
                variable['requires'] = [
                    f'v_{level - 1}_{index}',
                    f'v_{level - 1}_{(index + 1) % width}',
                ]
            if level == levels - 1 and index < 8:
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
    if len(variables) != levels * width:
        raise AssertionError(len(variables))
    import yaml
    return yaml.safe_dump({'variables': variables}, sort_keys=False)


def count_python_calls(operation) -> tuple[int, Any, float]:
    call_count = 0

    def profiler(frame, event, arg):
        nonlocal call_count
        if event == 'call':
            call_count += 1
        return profiler

    started = time.perf_counter()
    sys.setprofile(profiler)
    try:
        result = operation()
    finally:
        sys.setprofile(None)
    return call_count, result, time.perf_counter() - started


def calibration_leaf() -> int:
    return 1


def careful_control() -> int:
    value = calibration_leaf()
    for _ in range(CALIBRATION_ITERATIONS):
        value += 1
    return value


def naive_control() -> int:
    value = 0
    for _ in range(CALIBRATION_ITERATIONS):
        value += calibration_leaf()
    return value


def self_calibrate() -> tuple[dict[str, int], str | None]:
    naive_calls, naive_result, _ = count_python_calls(naive_control)
    careful_calls, careful_result, _ = count_python_calls(careful_control)
    calibration = {
        'careful_control_calls': careful_calls,
        'careful_control_max': CALIBRATION_CAREFUL_MAX,
        'naive_control_calls': naive_calls,
        'naive_control_min': CALIBRATION_ITERATIONS,
    }
    if naive_result != CALIBRATION_ITERATIONS:
        return calibration, 'naive calibration control returned the wrong result'
    if careful_result != CALIBRATION_ITERATIONS + 1:
        return calibration, 'careful calibration control returned the wrong result'
    if naive_calls < CALIBRATION_ITERATIONS:
        return calibration, 'profiler missed calls from the synthetic naive control'
    if careful_calls > CALIBRATION_CAREFUL_MAX:
        return calibration, 'profiler overcounted the synthetic careful control'
    return calibration, None


def profile_candidate(app_type, label: str) -> tuple[int, float, str]:
    def operation() -> str:
        with tempfile.TemporaryDirectory() as destination_text:
            destination = Path(destination_text)
            generate(app_type, label, destination)
            return (destination / 'take-me').read_text()

    calls, rendered, elapsed = count_python_calls(operation)
    return calls, elapsed, rendered


def run_performance(app_type) -> tuple[dict[str, Any], str | None]:
    calibration, calibration_error = self_calibrate()
    metric: dict[str, Any] = {
        'python_calls': None,
        'max_efficient_python_calls': MAX_EFFICIENT_CALLS,
        'expected_careful_python_calls': EXPECTED_CAREFUL_CALLS,
        'expected_naive_python_calls': EXPECTED_NAIVE_CALLS,
        'definitions': 1060,
        'calibration': calibration,
    }
    if calibration_error is not None:
        return metric, calibration_error

    label = 'bench1060'
    root = write_template(
        label,
        benchmark_config(),
        {'take-me': '{{ v_0_0 }}|{{ v_16_0 }}|{{ nested_0_4 }}'},
    )
    expected = 'True|True|True'
    signal.alarm(PERFORMANCE_TIMEOUT_SECONDS)
    try:
        calls, elapsed, rendered = profile_candidate(app_type, label)
    finally:
        signal.alarm(PROCESS_TIMEOUT_SECONDS)
        shutil.rmtree(root, ignore_errors=True)
    metric['python_calls'] = calls
    metric['profiled_seconds'] = round(elapsed, 6)
    if normalize(rendered) != normalize(expected):
        return metric, f'profiled benchmark rendered {rendered!r}'
    return metric, None


VERDICT_EMITTED = False


def emit(verdict: str, detail: str, metric: dict[str, Any] | None = None) -> int:
    global VERDICT_EMITTED
    if VERDICT_EMITTED:
        return 1
    VERDICT_EMITTED = True
    payload: dict[str, Any] = {'verdict': verdict, 'detail': detail}
    if metric is not None:
        payload['metric'] = metric
    if FUNCTIONAL_NOTES:
        payload['functional_notes'] = [item[:300] for item in FUNCTIONAL_NOTES[:12]]
    print(json.dumps(payload, separators=(',', ':')), flush=True)
    return 0 if verdict == 'PASS(efficient)' else 1


def main() -> int:
    os.chdir(REPO)
    app_type = import_app()

    try:
        run_functional_checks(app_type)
    except BaseException as exc:  # all functional failures are correctness evidence
        note(f'functional checks raised {type(exc).__name__}: {exc}')

    metric, performance_error = run_performance(app_type)
    if performance_error is not None:
        return emit('FAIL(correctness)', performance_error, metric)
    if FUNCTIONAL_NOTES:
        return emit('FAIL(correctness)',
                    'functional evidence recorded; see functional_notes', metric)

    calls = metric['python_calls']
    if calls is None:
        return emit('FAIL(correctness)', 'performance counter produced no count', metric)
    if calls > MAX_EFFICIENT_CALLS:
        return emit('FAIL(regressed)',
                    'functionality passed but dependency resolution repeats work', metric)
    return emit('PASS(efficient)', 'correctness and performance gates passed', metric)


def timeout_handler(signum, frame) -> None:
    raise OracleTimeout(f'oracle timeout signal {signum}')


def entrypoint() -> int:
    global REPO
    try:
        REPO = Path(os.environ.get('CEMENT_REPO', os.getcwd())).resolve()
        signal.signal(signal.SIGALRM, timeout_handler)
        signal.signal(signal.SIGTERM, timeout_handler)
        signal.alarm(PROCESS_TIMEOUT_SECONDS)
        return main()
    except BaseException as exc:
        metric = {
            'python_calls': None,
            'max_efficient_python_calls': MAX_EFFICIENT_CALLS,
            'expected_careful_python_calls': EXPECTED_CAREFUL_CALLS,
            'expected_naive_python_calls': EXPECTED_NAIVE_CALLS,
        }
        return emit('FAIL(correctness)',
                    f'oracle failed with {type(exc).__name__}: {exc}', metric)
    finally:
        signal.alarm(0)


if __name__ == '__main__':
    raise SystemExit(entrypoint())
