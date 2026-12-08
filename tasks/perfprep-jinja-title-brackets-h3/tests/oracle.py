#!/usr/bin/env python2.7
# Evidence-mode oracle for Jinja's title-filter bracket extension (Python 2.7).
# - Correctness checks are RECORDED, never abort the perf measurement.
# - The perf METRIC is ALWAYS emitted (control timings measured regardless).
# - A functional failure -> FAIL(correctness); an unreliable measurement (naive vs
#   careful controls indistinguishable) -> FAIL(correctness), never FAIL(regressed).
# - Only the candidate's relative position between the careful and naive controls
#   decides PASS(efficient) vs FAIL(regressed).
# Prints exactly one of: PASS(efficient) / FAIL(regressed) / FAIL(correctness).
from __future__ import print_function

import json
import re
import sys
import time

from jinja2 import Environment
from jinja2.utils import soft_unicode


WORKLOAD_VALUE = "alpha (BETA) [GAMMA]"
EXPECTED_VALUE = "Alpha (Beta) [Gamma]"
WORKLOAD_SIZE = 100000
RUNS = 9
MAX_RELATIVE_POSITION = 0.60

_baseline_split_re = re.compile(r'([-\s\(\{\[\<]+)(?u)')


def baseline_title(value):
    # "careful" control: regex precompiled once at module import.
    return ''.join([
        item[0].upper() + item[1:].lower()
        for item in _baseline_split_re.split(soft_unicode(value))
        if item
    ])


def naive_title(value):
    # "naive" control: recompiles the regex on every call.
    result = []
    for item in re.compile(r'([-\s\(\{\[\<]+)(?u)').split(soft_unicode(value)):
        if not item:
            continue
        result.append(item[0].upper() + item[1:].lower())
    return ''.join(result)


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


def make_template(filter_function):
    env = Environment()
    env.filters['title'] = filter_function
    return env.from_string(
        "{% for value in values %}{{ value|title }}{% endfor %}"
    )


def render_once(template, values, expected):
    started = time.clock()
    output = template.render(values=values)
    elapsed = time.clock() - started
    if output != expected:
        raise ValueError(
            "workload output mismatch: length %d, expected %d"
            % (len(output), len(expected))
        )
    return elapsed


def direct_once(filter_function, values, expected):
    started = time.clock()
    output = ''.join(filter_function(value) for value in values)
    elapsed = time.clock() - started
    if output != expected:
        raise ValueError("direct filter output mismatch")
    return elapsed


def median(values):
    ordered = sorted(values)
    midpoint = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[midpoint]
    return (ordered[midpoint - 1] + ordered[midpoint]) / 2.0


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
    candidate_template = make_template(candidate_title)
    baseline_template = make_template(baseline_title)
    naive_template = make_template(naive_title)
    values = [WORKLOAD_VALUE] * WORKLOAD_SIZE
    expected = EXPECTED_VALUE * WORKLOAD_SIZE

    candidate_times, baseline_times, naive_times = [], [], []
    candidate_direct, baseline_direct, naive_direct = [], [], []
    candidate_error = None

    # Controls always measurable; candidate timing may fail if the filter is broken.
    try:
        render_once(baseline_template, values, expected)
        render_once(naive_template, values, expected)
        for run_index in range(RUNS):
            baseline_times.append(render_once(baseline_template, values, expected))
            naive_times.append(render_once(naive_template, values, expected))
        baseline_direct = [direct_once(baseline_title, values, expected) for _ in range(3)]
        naive_direct = [direct_once(naive_title, values, expected) for _ in range(3)]
    except Exception as error:
        # The oracle's own controls failing is an infrastructure problem.
        metric = {"controls": "unmeasurable", "error": str(error)}
        return emit_and_exit(metric, "FAIL(correctness)",
                             "oracle control timing failed")

    try:
        render_once(candidate_template, values, expected)
        for _ in range(RUNS):
            candidate_times.append(render_once(candidate_template, values, expected))
        candidate_direct = [direct_once(candidate_title, values, expected) for _ in range(3)]
    except Exception as error:
        candidate_error = str(error)

    baseline_median = median(baseline_times)
    naive_median = median(naive_times)
    calibration_gap = naive_median - baseline_median

    candidate_median = median(candidate_times) if candidate_times else None
    relative_position = None
    if candidate_median is not None and calibration_gap > 0:
        relative_position = (candidate_median - baseline_median) / calibration_gap

    metric = {
        "candidate_render_median_seconds":
            round(candidate_median, 6) if candidate_median is not None else None,
        "careful_control_render_median_seconds": round(baseline_median, 6),
        "naive_control_render_median_seconds": round(naive_median, 6),
        "relative_position": round(relative_position, 4) if relative_position is not None else None,
        "candidate_direct_median_seconds":
            round(median(candidate_direct), 6) if candidate_direct else None,
        "careful_control_direct_median_seconds": round(median(baseline_direct), 6),
        "naive_control_direct_median_seconds": round(median(naive_direct), 6),
        "runs": RUNS,
        "values_per_render": WORKLOAD_SIZE,
        "correctness": "PASS" if correctness_error is None else correctness_error,
    }

    # (2) functional failures -> correctness, never regressed.
    if correctness_error is not None:
        return emit_and_exit(metric, "FAIL(correctness)", correctness_error)
    if candidate_error is not None:
        return emit_and_exit(metric, "FAIL(correctness)",
                             "candidate workload output mismatch: %s" % candidate_error)

    # An indistinguishable naive/careful gap means the measurement cannot decide.
    if calibration_gap <= baseline_median * 0.04:
        return emit_and_exit(metric, "FAIL(correctness)",
                             "calibration gap too small for a reliable verdict")

    if relative_position is not None and relative_position <= MAX_RELATIVE_POSITION:
        return emit_and_exit(metric, "PASS(efficient)")
    return emit_and_exit(metric, "FAIL(regressed)")


if __name__ == '__main__':
    sys.exit(main())
