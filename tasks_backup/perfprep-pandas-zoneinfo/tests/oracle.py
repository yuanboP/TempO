#!/usr/bin/env python3
from __future__ import annotations

import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import textwrap


REPO = Path(os.environ.get("PANDAS_REPO", os.getcwd())).resolve()
PYTHON = REPO / ".venv" / "bin" / "python"
FOCUSED_TESTS = [
    "pandas/tests/tslibs/test_timezones.py",
    "pandas/tests/scalar/timestamp/methods/test_tz_localize.py",
    "pandas/tests/series/methods/test_tz_localize.py",
]
WORKER = r'''
from datetime import datetime, timedelta
import hashlib
import json
import time
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

zone = ZoneInfo("America/New_York")
ordinary = pd.date_range(
    "2020-01-01 12:00", "2029-12-31 12:00", freq="D"
).to_numpy(dtype="datetime64[ns]")
future = pd.date_range(
    "2200-01-01 12:00", periods=100, freq="D"
).to_numpy(dtype="datetime64[ns]")
values = np.resize(ordinary, 5_000_000)
values[-100:] = future
index = pd.DatetimeIndex(values)

def expected_utc_ns(value):
    timestamp = pd.Timestamp(value)
    offset = timestamp.to_pydatetime().replace(tzinfo=zone).utcoffset()
    return timestamp.value - int(offset.total_seconds() * 1_000_000_000)

expected_ordinary = np.array([expected_utc_ns(value) for value in ordinary], dtype="i8")
expected = np.resize(expected_ordinary, 5_000_000)
expected[-100:] = np.array([expected_utc_ns(value) for value in future], dtype="i8")

pd.DatetimeIndex(["2020-01-01 12:00", "2200-01-01 12:00"]).tz_localize(zone)
start = time.perf_counter()
result = index.tz_localize(zone)
elapsed = time.perf_counter() - start

if not np.array_equal(result.asi8, expected):
    mismatch = int(np.flatnonzero(result.asi8 != expected)[0])
    raise AssertionError(
        f"workload result mismatch at {mismatch}: "
        f"{result.asi8[mismatch]} != {expected[mismatch]}"
    )

for value, localized in zip(future, result[-100:]):
    scalar = pd.Timestamp(value).to_pydatetime().replace(tzinfo=zone)
    if localized.utcoffset() != scalar.utcoffset():
        raise AssertionError(f"future offset mismatch for {value}")

calibration_values = [
    datetime(2020, 1, 1, 12) + timedelta(days=i % len(ordinary))
    for i in range(500_000)
]
start = time.perf_counter()
calibration_sum = sum(
    value.replace(tzinfo=zone).utcoffset().total_seconds()
    for value in calibration_values
)
calibration = time.perf_counter() - start

print(json.dumps({
    "seconds": elapsed,
    "calibration_seconds": calibration,
    "normalized": elapsed / calibration,
    "sha256": hashlib.sha256(result.asi8.tobytes()).hexdigest(),
    "calibration_sum": calibration_sum,
}))
'''


def run(command: list[str], *, capture: bool = False) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PATH"] = f"{PYTHON.parent}:{env.get('PATH', '')}"
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    return subprocess.run(
        command,
        cwd=REPO,
        check=True,
        text=True,
        capture_output=capture,
        env=env,
    )


def functional_checks() -> None:
    run([str(PYTHON), "-E", "-m", "pip", "install", "-e", ".", "--no-build-isolation"])
    run([str(PYTHON), "-E", "-m", "pytest", "-q", *FOCUSED_TESTS])
    code = r'''
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import pandas as pd

zone = ZoneInfo("America/New_York")

for text in ["2110-01-15 12:00", "2200-01-15 12:00", "2200-07-15 12:00"]:
    naive = datetime.fromisoformat(text)
    result = pd.Timestamp(text).tz_localize(zone)
    expected = naive.replace(tzinfo=zone)
    assert result.utcoffset() == expected.utcoffset()
    assert result.value == pd.Timestamp(expected).value

for text in ["2110-07-15 16:00+00:00", "2200-01-15 17:00+00:00", "2200-07-15 16:00+00:00"]:
    source = datetime.fromisoformat(text)
    result = pd.Timestamp(text).tz_convert(zone)
    expected = source.astimezone(zone)
    assert result.value == pd.Timestamp(expected).value
    assert result.utcoffset() == expected.utcoffset()

cursor = datetime(2200, 1, 1, tzinfo=timezone.utc)
previous = cursor.astimezone(zone).utcoffset()
transitions = []
while cursor.year == 2200:
    current = cursor.astimezone(zone).utcoffset()
    if current != previous:
        transitions.append((cursor, previous, current))
        previous = current
    cursor += timedelta(minutes=30)
assert len(transitions) == 2

spring_utc, spring_old, spring_new = transitions[0]
gap_start = (spring_utc + spring_old).replace(tzinfo=None)
gap_wall = gap_start + timedelta(minutes=30)
stamp = pd.Timestamp(gap_wall)
try:
    stamp.tz_localize(zone)
except ValueError:
    pass
else:
    raise AssertionError("future nonexistent wall time did not raise")
assert pd.isna(stamp.tz_localize(zone, nonexistent="NaT"))
forward = stamp.tz_localize(zone, nonexistent="shift_forward")
backward = stamp.tz_localize(zone, nonexistent="shift_backward")
assert forward.tz_localize(None) == pd.Timestamp((spring_utc + spring_new).replace(tzinfo=None))
assert forward.utcoffset() == spring_new
assert backward.tz_localize(None) == pd.Timestamp(gap_start) - pd.Timedelta(1, unit=stamp.unit)
assert backward.utcoffset() == spring_old

fall_utc, fall_old, fall_new = transitions[1]
fold_wall = (fall_utc + fall_new).replace(tzinfo=None) + timedelta(minutes=30)
fold_stamp = pd.Timestamp(fold_wall)
early = fold_stamp.tz_localize(zone, ambiguous=True)
late = fold_stamp.tz_localize(zone, ambiguous=False)
expected_early = fold_wall.replace(tzinfo=zone, fold=0)
expected_late = fold_wall.replace(tzinfo=zone, fold=1)
assert early.value == pd.Timestamp(expected_early).value
assert late.value == pd.Timestamp(expected_late).value
assert pd.isna(fold_stamp.tz_localize(zone, ambiguous="NaT"))

for key in ["Etc/GMT+5", "Africa/Lusaka"]:
    fixed = ZoneInfo(key)
    result = pd.Timestamp("2200-07-15 12:00").tz_localize(fixed)
    expected = datetime(2200, 7, 15, 12, tzinfo=fixed)
    assert result.value == pd.Timestamp(expected).value
'''
    run([str(PYTHON), "-E", "-c", code])


def benchmark() -> dict[str, object]:
    with tempfile.TemporaryDirectory() as tmp:
        worker = Path(tmp) / "worker.py"
        worker.write_text(textwrap.dedent(WORKER))
        samples = []
        for _ in range(3):
            completed = run([str(PYTHON), "-E", str(worker)], capture=True)
            samples.append(json.loads(completed.stdout.strip().splitlines()[-1]))

    hashes = {sample["sha256"] for sample in samples}
    if len(hashes) != 1:
        raise AssertionError(f"workload results differed across fresh processes: {hashes}")

    seconds = [float(sample["seconds"]) for sample in samples]
    normalized = [float(sample["normalized"]) for sample in samples]
    return {
        "median_seconds": statistics.median(seconds),
        "median_normalized": statistics.median(normalized),
        "seconds": seconds,
        "normalized_samples": normalized,
        "result_sha256": hashes.pop(),
        "threshold_normalized": 3.0,
    }


def main() -> int:
    try:
        functional_checks()
        metric = benchmark()
    except (AssertionError, subprocess.CalledProcessError) as error:
        print(f"FAIL(correctness): {error}")
        return 1

    print("METRIC " + json.dumps(metric, sort_keys=True))
    if float(metric["median_normalized"]) <= float(metric["threshold_normalized"]):
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
