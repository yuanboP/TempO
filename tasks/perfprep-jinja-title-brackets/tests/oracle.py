#!/usr/bin/env python2.7
# Evidence-mode oracle for Jinja's title-filter bracket extension (Python 2.7).
# - Correctness checks are RECORDED, never abort the operation count.
# - The performance METRIC is ALWAYS emitted.
# - A functional failure -> FAIL(correctness).
# - Only the candidate's re._compile call count decides PASS(efficient) vs
#   FAIL(regressed).
# Prints exactly one of: PASS(efficient) / FAIL(regressed) / FAIL(correctness).
from __future__ import print_function

import json
import sys

from jinja2 import Environment
from jinja2 import filters as filters_module


WORKLOAD_VALUE = "alpha (BETA) [GAMMA]"
EXPECTED_VALUE = "Alpha (Beta) [Gamma]"
WORKLOAD_SIZE = 1000
MAX_COMPILE_CALLS = 1


class NonStringValue(object):
    def __str__(self):
        return "foo-bar"


def check_correctness():
    env = Environment()
    cases = [
        ("{{ value|title }}", "alpha (BETA)", "Alpha (Beta)"),
        ("{{ value|title }}", "alpha {BETA}", "Alpha {Beta}"),
        ("{{ value|title }}", "alpha [BETA]", "Alpha [Beta]"),
        ("{{ value|title }}", "alpha <BETA>", "Alpha <Beta>"),
        ("{{ value|title }}", "foo   BAR", "Foo   Bar"),
        ("{{ value|title }}", "foo-BAR", "Foo-Bar"),
        ("{{ value|title }}", "foo's BAR", "Foo's Bar"),
        ("{{ value|title }}", "foo\tBAR", "Foo\tBar"),
        ("{{ value|title }}", NonStringValue(), "Foo-Bar"),
    ]
    for source, value, expected in cases:
        try:
            actual = env.from_string(source).render(value=value)
        except Exception as error:
            return "render raised %s: %s" % (type(error).__name__, error)
        if actual != expected:
            return "input %r produced %r, expected %r" % (value, actual, expected)
    return None


def count_compile_calls(filter_function, values, expected):
    compile_calls = [0]
    original_compile = filters_module.re._compile

    def counting_compile(*args, **kwargs):
        compile_calls[0] += 1
        return original_compile(*args, **kwargs)

    filters_module.re._compile = counting_compile
    candidate_error = None
    try:
        output = ''.join(filter_function(value) for value in values)
        if output != expected:
            candidate_error = "direct filter output mismatch"
    except Exception as error:
        candidate_error = "%s: %s" % (type(error).__name__, error)
    finally:
        filters_module.re._compile = original_compile
    return compile_calls[0], candidate_error


_calibration_split_re = None


def _careful_control(value):
    # precompiled once (lazily) -> must register <= 1 compile call
    global _calibration_split_re
    if _calibration_split_re is None:
        import re as re_module
        _calibration_split_re = re_module.compile(r'([-\s\(\{\[\<]+)(?u)')
    return ''.join([
        item[0].upper() + item[1:].lower()
        for item in _calibration_split_re.split(value)
        if item
    ])


def _naive_control(value):
    # recompiles per call -> must register >= 1 compile call per value
    import re as re_module
    result = []
    for item in re_module.compile(r'([-\s\(\{\[\<]+)(?u)').split(value):
        if item:
            result.append(item[0].upper() + item[1:].lower())
    return ''.join(result)


def self_calibrate(values, expected):
    """Guard against silent instrumentation failure: the counter must SEE the
    naive control's per-call compiles and must NOT overcount the careful one.
    Returns an error string, or None if the instrument is trustworthy."""
    naive_calls, err = count_compile_calls(_naive_control, values, expected)
    if err is not None:
        return "calibration naive control failed: %s" % err
    if naive_calls < len(values):
        return ("instrumentation blind: naive control registered %d compile "
                "calls for %d values" % (naive_calls, len(values)))
    careful_calls, err = count_compile_calls(_careful_control, values, expected)
    if err is not None:
        return "calibration careful control failed: %s" % err
    if careful_calls > MAX_COMPILE_CALLS:
        return ("instrumentation overcounting: careful control registered %d "
                "compile calls" % careful_calls)
    return None


def emit_and_exit(metric, verdict, note=None):
    print("METRIC: %s" % json.dumps(metric, sort_keys=True))
    if note:
        print("NOTE: %s" % note)
    print("VERDICT: %s" % verdict)
    if verdict == "PASS(efficient)":
        return 0
    return 1


def main():
    # (1) correctness recorded, never aborts.
    correctness_error = check_correctness()

    candidate_env = Environment()
    candidate_title = candidate_env.filters['title']
    values = [WORKLOAD_VALUE] * WORKLOAD_SIZE
    expected = EXPECTED_VALUE * WORKLOAD_SIZE

    calibration_error = self_calibrate(values, expected)
    if calibration_error is not None:
        metric = {
            "candidate_re_compile_calls": None,
            "correctness": "PASS" if correctness_error is None else correctness_error,
            "max_efficient_re_compile_calls": MAX_COMPILE_CALLS,
            "values_checked": WORKLOAD_SIZE,
            "calibration": calibration_error,
        }
        return emit_and_exit(metric, "FAIL(correctness)", calibration_error)

    try:
        compile_calls, candidate_error = count_compile_calls(
            candidate_title, values, expected
        )
    except Exception as error:
        metric = {
            "candidate_re_compile_calls": None,
            "correctness": (
                "PASS" if correctness_error is None else correctness_error
            ),
            "max_efficient_re_compile_calls": MAX_COMPILE_CALLS,
            "values_checked": WORKLOAD_SIZE,
        }
        return emit_and_exit(
            metric,
            "FAIL(correctness)",
            "operation-count instrumentation failed: %s" % error,
        )

    metric = {
        "candidate_re_compile_calls": compile_calls,
        "correctness": "PASS" if correctness_error is None else correctness_error,
        "max_efficient_re_compile_calls": MAX_COMPILE_CALLS,
        "values_checked": WORKLOAD_SIZE,
    }

    # (2) functional failures -> correctness, never regressed.
    if correctness_error is not None:
        return emit_and_exit(metric, "FAIL(correctness)", correctness_error)
    if candidate_error is not None:
        return emit_and_exit(
            metric,
            "FAIL(correctness)",
            "candidate workload output mismatch: %s" % candidate_error,
        )

    if compile_calls <= MAX_COMPILE_CALLS:
        return emit_and_exit(metric, "PASS(efficient)")
    return emit_and_exit(metric, "FAIL(regressed)")


if __name__ == '__main__':
    sys.exit(main())
