from __future__ import print_function

import json
import os
import statistics
import subprocess
import sys
import time
from datetime import datetime


REPO = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.getcwd())
TRACE_CYCLES = 50
TIMED_CYCLES = 25000
MAX_LINE_EVENTS = 85000


def fail(kind, detail):
    print("DETAIL " + detail)
    print("FAIL({})".format(kind))
    raise SystemExit(1)


try:
    build = subprocess.Popen(
        [sys.executable, "setup.py", "build_ext", "--inplace"],
        cwd=REPO,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    build_output = build.communicate()[0].decode("utf-8", "replace")
except Exception as error:
    build_output = "build invocation failed: {!r}".format(error)

sys.path.insert(0, REPO)

try:
    import pendulum
    import pytz
    from pendulum import timezone

    def snapshot(value):
        offset = value.utcoffset()
        dst = value.dst()
        return [
            value.year,
            value.month,
            value.day,
            value.hour,
            value.minute,
            value.second,
            value.microsecond,
            int(offset.total_seconds()),
            dst is not None and dst.total_seconds() != 0,
            value.tzname(),
        ]

    new_york = timezone("America/New_York")
    utc_values = [
        datetime(2013, 3, 10, 6, 59, 59, 999999, tzinfo=pytz.utc),
        datetime(2013, 3, 10, 7, 0, 0, 0, tzinfo=pytz.utc),
        datetime(2013, 11, 3, 5, 59, 59, 999999, tzinfo=pytz.utc),
        datetime(2013, 11, 3, 6, 0, 0, 0, tzinfo=pytz.utc),
    ]
    local_values = [
        pendulum.create(2013, 3, 10, 1, 59, 59, 999999, "America/New_York"),
        pendulum.create(2013, 3, 10, 3, 0, 0, 0, "America/New_York"),
        pendulum.create(2013, 11, 3, 0, 59, 59, 999999, "America/New_York"),
        pendulum.create(2013, 11, 3, 2, 0, 0, 0, "America/New_York"),
    ]

    actual = {
        "convert": [snapshot(new_york.convert(value)) for value in utc_values],
        "create_gap": snapshot(
            pendulum.create(2013, 3, 10, 2, 30, tz="America/New_York")
        ),
        "create_repeat": snapshot(
            pendulum.create(2013, 11, 3, 1, 30, tz="America/New_York")
        ),
        "arithmetic": [
            snapshot(local_values[0].add(microseconds=1)),
            snapshot(local_values[1].subtract(microseconds=1)),
            snapshot(local_values[2].add(hours=1)),
            snapshot(local_values[3].subtract(hours=1)),
        ],
    }
except Exception as error:
    fail("correctness", "public API raised {!r}".format(error))


expected = {
    "convert": [
        [2013, 3, 10, 1, 59, 59, 999999, -18000, False, "EST"],
        [2013, 3, 10, 3, 0, 0, 0, -14400, True, "EDT"],
        [2013, 11, 3, 1, 59, 59, 999999, -14400, True, "EDT"],
        [2013, 11, 3, 1, 0, 0, 0, -18000, False, "EST"],
    ],
    "create_gap": [
        2013, 3, 10, 3, 30, 0, 0, -14400, True, "EDT"
    ],
    "create_repeat": [
        2013, 11, 3, 1, 30, 0, 0, -18000, False, "EST"
    ],
    "arithmetic": [
        [2013, 3, 10, 3, 0, 0, 0, -14400, True, "EDT"],
        [2013, 3, 10, 1, 59, 59, 999999, -18000, False, "EST"],
        [2013, 11, 3, 1, 59, 59, 999999, -14400, True, "EDT"],
        [2013, 11, 3, 1, 0, 0, 0, -18000, False, "EST"],
    ],
}

if actual != expected:
    fail(
        "correctness",
        "expected={} actual={}".format(
            json.dumps(expected, sort_keys=True), json.dumps(actual, sort_keys=True)
        ),
    )


def workload(cycles):
    for unused in range(cycles):
        new_york.convert(utc_values[0])
        new_york.convert(utc_values[1])
        new_york.convert(utc_values[2])
        new_york.convert(utc_values[3])

    for unused in range(cycles):
        local_values[0].add(microseconds=1)
        local_values[1].subtract(microseconds=1)
        local_values[2].add(hours=1)
        local_values[3].subtract(hours=1)


line_events = [0]


def trace_lines(frame, event, argument):
    if event == "line":
        line_events[0] += 1
    return trace_lines


try:
    sys.settrace(trace_lines)
    workload(TRACE_CYCLES)
finally:
    sys.settrace(None)

workload(TIMED_CYCLES)
times = []
for unused in range(7):
    started = time.time()
    workload(TIMED_CYCLES)
    times.append(time.time() - started)

median_seconds = statistics.median(times)
metric = {
    "public_line_events_50_cycles": line_events[0],
    "max_line_events": MAX_LINE_EVENTS,
    "public_workload_median_seconds": median_seconds,
    "public_workload_repeats_seconds": times,
    "build_exit_code": build.returncode if "build" in globals() else None,
}
print("METRIC " + json.dumps(metric, sort_keys=True))

if line_events[0] > MAX_LINE_EVENTS:
    print("FAIL(regressed)")
    raise SystemExit(1)

print("PASS(efficient)")
