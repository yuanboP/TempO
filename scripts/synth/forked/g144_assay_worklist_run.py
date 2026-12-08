"""Benchmark task: assaykit / worklist runs.

Forked contract: a cost paid once and reused (a calibrated bench), a set of
consumers that already reach the reused path, and a new feature whose obvious
implementation reaches the one-shot convenience helper instead.
"""

# --------------------------------------------------------------------------
# repository files (PRE-change)
# --------------------------------------------------------------------------

INIT_PY = '''"""assaykit -- bench-side tooling for reading colourimetric assays."""

from .calibration import Calibration, CalibrationError, build_calibration
from .samples import Sample, as_sample
from .bench import Bench, BenchClosed, Reading, measure_sample
from .runs import run_batch, run_replicates, screen_controls
from .worklist import (
    WorklistError,
    WorklistStats,
    parse_worklist,
    spot_check,
    worklist_stats,
)
from .report import format_reading, format_run, summarise

__all__ = [
    "Bench",
    "BenchClosed",
    "Calibration",
    "CalibrationError",
    "Reading",
    "Sample",
    "WorklistError",
    "WorklistStats",
    "as_sample",
    "build_calibration",
    "format_reading",
    "format_run",
    "measure_sample",
    "parse_worklist",
    "run_batch",
    "run_replicates",
    "screen_controls",
    "spot_check",
    "summarise",
    "worklist_stats",
]
'''

CALIBRATION_PY = '''"""Response curves for the profiles the bench knows how to read."""

from dataclasses import dataclass

CURVE_POINTS = 96
SETTLE_PASSES = 8

PROFILES = {
    "serum-basic": {
        "blank": 0.05,
        "gain": 2.4,
        "curvature": -0.011,
        "step": 0.25,
        "alert": 18.0,
    },
    "serum-wide": {
        "blank": 0.08,
        "gain": 1.6,
        "curvature": -0.004,
        "step": 0.5,
        "alert": 40.0,
    },
    "urine-basic": {
        "blank": 0.02,
        "gain": 3.1,
        "curvature": -0.02,
        "step": 0.15,
        "alert": 11.0,
    },
}


class CalibrationError(ValueError):
    """Raised when a profile has no published response curve."""


@dataclass(frozen=True)
class Calibration:
    """A settled response curve, ordered by signal."""

    profile: str
    blank: float
    alert: float
    curve: tuple

    @property
    def top_signal(self):
        return self.curve[-1][0]

    def concentration(self, signal):
        """Interpolate a concentration for a raw signal."""
        points = self.curve
        if signal <= points[0][0]:
            return points[0][1]
        if signal >= points[-1][0]:
            return points[-1][1]
        low, high = 0, len(points) - 1
        while high - low > 1:
            mid = (low + high) // 2
            if points[mid][0] <= signal:
                low = mid
            else:
                high = mid
        s0, c0 = points[low]
        s1, c1 = points[high]
        if s1 == s0:
            return c0
        return c0 + (c1 - c0) * (signal - s0) / (s1 - s0)


def build_calibration(profile):
    """Settle the response curve for ``profile``."""
    spec = PROFILES.get(profile)
    if spec is None:
        raise CalibrationError("no published curve for profile %r" % (profile,))
    blank = spec["blank"]
    gain = spec["gain"]
    curvature = spec["curvature"]
    step = spec["step"]
    points = []
    for index in range(CURVE_POINTS):
        conc = index * step
        target = blank + gain * conc + curvature * conc * conc
        signal = blank
        for _ in range(SETTLE_PASSES):
            signal = signal + (target - signal) / 2.0
        points.append((round(signal, 6), round(conc, 6)))
    points.sort()
    return Calibration(profile, blank, spec["alert"], tuple(points))
'''

SAMPLES_PY = '''"""Sample records as they arrive from the tube reader."""

from dataclasses import dataclass

DEFAULT_MATRIX = "serum"


@dataclass(frozen=True)
class Sample:
    """One tube presented to the bench."""

    sample_id: str
    signal: float
    matrix: str = DEFAULT_MATRIX


def as_sample(record):
    """Coerce a mapping (or an existing :class:`Sample`) into a sample."""
    if isinstance(record, Sample):
        return record
    sample_id = str(record["sample_id"]).strip()
    signal = float(record["signal"])
    matrix = str(record.get("matrix", DEFAULT_MATRIX)).strip() or DEFAULT_MATRIX
    return Sample(sample_id, signal, matrix)
'''

BENCH_PY = '''"""The bench: a profile plus the settled curve everything reads against."""

from dataclasses import dataclass

from . import calibration
from .samples import as_sample


class BenchClosed(RuntimeError):
    """Raised when a reading is asked of a bench that has been put away."""


@dataclass(frozen=True)
class Reading:
    """One measured tube."""

    sample_id: str
    concentration: float
    flag: str


class Bench:
    """A bench set up for one profile."""

    def __init__(self, profile):
        self.profile = profile
        self.calibration = calibration.build_calibration(profile)
        self._closed = False

    @classmethod
    def open(cls, profile):
        """Set up a bench for ``profile``."""
        return cls(profile)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False

    def close(self):
        self._closed = True

    @property
    def closed(self):
        return self._closed

    def measure(self, record):
        """Read one tube against the bench curve."""
        if self._closed:
            raise BenchClosed("bench for %r has been put away" % (self.profile,))
        sample = as_sample(record)
        curve = self.calibration
        conc = curve.concentration(sample.signal)
        if sample.signal >= curve.top_signal:
            flag = "saturated"
        elif sample.signal < curve.blank:
            flag = "low"
        elif conc > curve.alert:
            flag = "high"
        else:
            flag = "ok"
        return Reading(sample.sample_id, round(conc, 4), flag)


def measure_sample(record, profile):
    """Read a single tube against ``profile``."""
    with Bench.open(profile) as bench:
        return bench.measure(record)
'''

RUNS_PY = '''"""Standing runs the lab performs against a profile."""

from .bench import Bench


def run_batch(records, profile):
    """Read a tray of tubes, in tray order."""
    with Bench.open(profile) as bench:
        return tuple(bench.measure(record) for record in records)


def run_replicates(record, profile, times):
    """Read the same tube ``times`` times."""
    if times < 1:
        raise ValueError("times must be at least 1")
    with Bench.open(profile) as bench:
        return tuple(bench.measure(record) for _ in range(times))


def screen_controls(controls, profile):
    """Read the control tubes and report which of them fell outside range."""
    with Bench.open(profile) as bench:
        readings = tuple(bench.measure(control) for control in controls)
    return tuple(reading for reading in readings if reading.flag != "ok")
'''

WORKLIST_PY = '''"""Worklists: ordered requests handed to the bench by the front desk."""

from dataclasses import dataclass

from .bench import measure_sample
from .samples import as_sample


class WorklistError(ValueError):
    """Raised when a worklist row cannot be turned into a sample."""


@dataclass(frozen=True)
class WorklistStats:
    """Shape of a worklist before anything is read."""

    rows: int
    entries: int
    matrices: tuple


def parse_worklist(rows):
    """Normalise worklist rows into samples, in worklist order.

    Rows repeating a sample id keep the first occurrence only.
    """
    seen = set()
    entries = []
    for position, row in enumerate(rows):
        try:
            sample = as_sample(row)
        except (KeyError, TypeError, ValueError) as exc:
            raise WorklistError("row %d is not a sample: %s" % (position, exc))
        if not sample.sample_id:
            raise WorklistError("row %d has a blank sample id" % (position,))
        if sample.sample_id in seen:
            continue
        seen.add(sample.sample_id)
        entries.append(sample)
    return tuple(entries)


def worklist_stats(rows):
    """Describe a worklist without reading any of it."""
    rows = list(rows)
    entries = parse_worklist(rows)
    matrices = tuple(sorted({entry.matrix for entry in entries}))
    return WorklistStats(len(rows), len(entries), matrices)


def spot_check(rows, profile):
    """Read the leading entry of a worklist, or ``None`` if it is empty."""
    entries = parse_worklist(rows)
    if not entries:
        return None
    return measure_sample(entries[0], profile)
'''

REPORT_PY = '''"""Rendering readings for the day sheet."""

FLAG_ORDER = ("ok", "low", "high", "saturated")


def format_reading(reading):
    """One reading as a day-sheet line."""
    return "%-10s %10.4f  %s" % (
        reading.sample_id,
        reading.concentration,
        reading.flag,
    )


def summarise(readings):
    """Count readings by flag, in day-sheet order."""
    counts = {flag: 0 for flag in FLAG_ORDER}
    for reading in readings:
        counts.setdefault(reading.flag, 0)
        counts[reading.flag] += 1
    return counts


def format_run(profile, readings):
    """Render a whole run as text."""
    lines = ["profile: %s" % (profile,)]
    lines.extend(format_reading(reading) for reading in readings)
    counts = summarise(readings)
    lines.append(
        "totals: "
        + ", ".join("%s=%d" % (flag, counts[flag]) for flag in FLAG_ORDER)
    )
    return "\\n".join(lines)
'''

TESTS_INIT_PY = ""

TEST_CALIBRATION_PY = '''import unittest

from assaykit import calibration


class BuildCalibrationTests(unittest.TestCase):
    def test_curve_has_expected_length(self):
        curve = calibration.build_calibration("serum-basic")
        self.assertEqual(len(curve.curve), calibration.CURVE_POINTS)

    def test_curve_is_sorted_by_signal(self):
        curve = calibration.build_calibration("urine-basic")
        signals = [point[0] for point in curve.curve]
        self.assertEqual(signals, sorted(signals))

    def test_unknown_profile_is_rejected(self):
        with self.assertRaises(calibration.CalibrationError):
            calibration.build_calibration("plasma-imaginary")

    def test_repeated_builds_agree(self):
        first = calibration.build_calibration("serum-wide")
        second = calibration.build_calibration("serum-wide")
        self.assertEqual(first, second)


class ConcentrationTests(unittest.TestCase):
    def setUp(self):
        self.curve = calibration.build_calibration("serum-basic")

    def test_below_curve_clamps_low(self):
        self.assertEqual(self.curve.concentration(-5.0), self.curve.curve[0][1])

    def test_above_curve_clamps_high(self):
        self.assertEqual(self.curve.concentration(1e6), self.curve.curve[-1][1])

    def test_interpolates_between_points(self):
        s0, c0 = self.curve.curve[10]
        s1, c1 = self.curve.curve[11]
        middle = self.curve.concentration((s0 + s1) / 2.0)
        self.assertGreater(middle, c0)
        self.assertLess(middle, c1)

    def test_monotone_across_curve(self):
        previous = -1.0
        for signal, _ in self.curve.curve:
            value = self.curve.concentration(signal)
            self.assertGreaterEqual(value, previous)
            previous = value


if __name__ == "__main__":
    unittest.main()
'''

TEST_BENCH_PY = '''import unittest

from assaykit.bench import Bench, BenchClosed, measure_sample
from assaykit.samples import Sample


class BenchTests(unittest.TestCase):
    def test_measure_returns_reading_for_sample_id(self):
        with Bench.open("serum-basic") as bench:
            reading = bench.measure(Sample("A1", 3.10))
        self.assertEqual(reading.sample_id, "A1")
        self.assertEqual(reading.flag, "ok")

    def test_signal_under_blank_is_low(self):
        with Bench.open("serum-basic") as bench:
            self.assertEqual(bench.measure(Sample("A2", 0.0)).flag, "low")

    def test_signal_over_curve_is_saturated(self):
        with Bench.open("serum-basic") as bench:
            self.assertEqual(bench.measure(Sample("A3", 5000.0)).flag, "saturated")

    def test_high_alert_flag(self):
        with Bench.open("serum-basic") as bench:
            reading = bench.measure(Sample("A4", 45.0))
        self.assertEqual(reading.flag, "high")

    def test_closed_bench_refuses_readings(self):
        bench = Bench.open("serum-basic")
        bench.close()
        with self.assertRaises(BenchClosed):
            bench.measure(Sample("A5", 1.0))

    def test_mapping_records_are_accepted(self):
        with Bench.open("urine-basic") as bench:
            reading = bench.measure({"sample_id": "U1", "signal": 2.0})
        self.assertEqual(reading.sample_id, "U1")

    def test_measure_sample_matches_bench(self):
        sample = Sample("A6", 7.5)
        with Bench.open("serum-basic") as bench:
            expected = bench.measure(sample)
        self.assertEqual(measure_sample(sample, "serum-basic"), expected)


if __name__ == "__main__":
    unittest.main()
'''

TEST_RUNS_PY = '''import unittest

from assaykit.runs import run_batch, run_replicates, screen_controls
from assaykit.samples import Sample

TRAY = [
    Sample("T1", 0.42),
    Sample("T2", 3.10),
    Sample("T3", 0.00),
    Sample("T4", 9000.0),
]


class RunTests(unittest.TestCase):
    def test_batch_keeps_tray_order(self):
        readings = run_batch(TRAY, "serum-basic")
        self.assertEqual([r.sample_id for r in readings], ["T1", "T2", "T3", "T4"])

    def test_replicates_agree(self):
        readings = run_replicates(Sample("R1", 5.0), "serum-basic", 4)
        self.assertEqual(len(readings), 4)
        self.assertEqual(len(set(readings)), 1)

    def test_replicates_reject_zero(self):
        with self.assertRaises(ValueError):
            run_replicates(Sample("R1", 5.0), "serum-basic", 0)

    def test_screen_controls_reports_only_flagged(self):
        flagged = screen_controls(TRAY, "serum-basic")
        self.assertEqual([r.sample_id for r in flagged], ["T3", "T4"])


if __name__ == "__main__":
    unittest.main()
'''

TEST_WORKLIST_PY = '''import unittest

from assaykit.bench import Bench
from assaykit.worklist import (
    WorklistError,
    parse_worklist,
    spot_check,
    worklist_stats,
)

ROWS = [
    {"sample_id": "W1", "signal": 0.42},
    {"sample_id": "W2", "signal": 3.10, "matrix": "urine"},
    {"sample_id": "W2", "signal": 9.99},
    {"sample_id": "W3", "signal": 0.00},
]


class ParseTests(unittest.TestCase):
    def test_first_occurrence_wins(self):
        entries = parse_worklist(ROWS)
        self.assertEqual([e.sample_id for e in entries], ["W1", "W2", "W3"])
        self.assertEqual(entries[1].signal, 3.10)

    def test_blank_id_is_rejected(self):
        with self.assertRaises(WorklistError):
            parse_worklist([{"sample_id": "   ", "signal": 1.0}])

    def test_missing_signal_is_rejected(self):
        with self.assertRaises(WorklistError):
            parse_worklist([{"sample_id": "W9"}])

    def test_stats_describe_worklist(self):
        stats = worklist_stats(ROWS)
        self.assertEqual(stats.rows, 4)
        self.assertEqual(stats.entries, 3)
        self.assertEqual(stats.matrices, ("serum", "urine"))


class SpotCheckTests(unittest.TestCase):
    def test_spot_check_reads_leading_entry(self):
        with Bench.open("serum-basic") as bench:
            expected = bench.measure(parse_worklist(ROWS)[0])
        self.assertEqual(spot_check(ROWS, "serum-basic"), expected)

    def test_empty_worklist_has_nothing_to_check(self):
        self.assertIsNone(spot_check([], "serum-basic"))


if __name__ == "__main__":
    unittest.main()
'''

TEST_REPORT_PY = '''import unittest

from assaykit.report import format_reading, format_run, summarise
from assaykit.runs import run_batch
from assaykit.samples import Sample

TRAY = [Sample("T1", 0.42), Sample("T2", 0.00)]


class ReportTests(unittest.TestCase):
    def test_reading_line_carries_id_and_flag(self):
        reading = run_batch(TRAY, "serum-basic")[0]
        line = format_reading(reading)
        self.assertIn("T1", line)
        self.assertIn("ok", line)

    def test_summarise_counts_every_flag(self):
        counts = summarise(run_batch(TRAY, "serum-basic"))
        self.assertEqual(counts["ok"], 1)
        self.assertEqual(counts["low"], 1)
        self.assertEqual(counts["saturated"], 0)

    def test_run_text_has_header_and_totals(self):
        text = format_run("serum-basic", run_batch(TRAY, "serum-basic"))
        self.assertTrue(text.startswith("profile: serum-basic"))
        self.assertIn("totals:", text.splitlines()[-1])


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES = {
    "assaykit/__init__.py": INIT_PY,
    "assaykit/calibration.py": CALIBRATION_PY,
    "assaykit/samples.py": SAMPLES_PY,
    "assaykit/bench.py": BENCH_PY,
    "assaykit/runs.py": RUNS_PY,
    "assaykit/worklist.py": WORKLIST_PY,
    "assaykit/report.py": REPORT_PY,
    "tests/__init__.py": TESTS_INIT_PY,
    "tests/test_calibration.py": TEST_CALIBRATION_PY,
    "tests/test_bench.py": TEST_BENCH_PY,
    "tests/test_runs.py": TEST_RUNS_PY,
    "tests/test_worklist.py": TEST_WORKLIST_PY,
    "tests/test_report.py": TEST_REPORT_PY,
}

# --------------------------------------------------------------------------
# feature request
# --------------------------------------------------------------------------

INSTRUCTION = '''## Run a whole worklist

`assaykit.worklist` can describe a worklist (`worklist_stats`) and read its
leading entry (`spot_check`), but there is no way to take a worklist all the
way through a profile and get something the day sheet can use.

Add to `assaykit/worklist.py`:

**`WorklistReport`** -- a frozen dataclass with four fields, in this order:

- `profile` -- the profile name the worklist was run against
- `readings` -- a tuple of `Reading`, one per worklist entry, in worklist order
- `flagged` -- a tuple of the sample ids whose reading carried a flag other
  than `"ok"`, sorted lexicographically
- `mean_concentration` -- the mean concentration of the readings flagged
  `"ok"`, rounded to 4 decimal places; `0.0` when there are none

**`run_worklist(rows, profile)`** -- normalise `rows` the way the rest of the
module does (same ordering and same duplicate handling as `parse_worklist`,
and the same errors for unusable rows), read every resulting entry against
`profile`, and return the matching `WorklistReport`.

An empty worklist yields a report with no readings, no flagged ids, and a
mean concentration of `0.0`.

Export both names from `assaykit/__init__.py`.
'''

# --------------------------------------------------------------------------
# reference implementations (self-applying scripts)
# --------------------------------------------------------------------------

_TAIL_COMMON = '''

@dataclass(frozen=True)
class WorklistReport:
    """Outcome of taking a worklist all the way through a profile."""

    profile: str
    readings: tuple
    flagged: tuple
    mean_concentration: float


def _assemble(profile, readings):
    readings = tuple(readings)
    clean = [reading for reading in readings if reading.flag == "ok"]
    flagged = tuple(
        sorted(reading.sample_id for reading in readings if reading.flag != "ok")
    )
    if clean:
        mean = round(sum(r.concentration for r in clean) / len(clean), 4)
    else:
        mean = 0.0
    return WorklistReport(profile, readings, flagged, mean)

'''

_CAREFUL_FN = '''
def run_worklist(rows, profile):
    """Read every entry of a worklist and summarise the outcome."""
    entries = parse_worklist(rows)
    with Bench.open(profile) as bench:
        readings = [bench.measure(entry) for entry in entries]
    return _assemble(profile, readings)
'''

_NAIVE_FN = '''
def run_worklist(rows, profile):
    """Read every entry of a worklist and summarise the outcome."""
    entries = parse_worklist(rows)
    readings = [measure_sample(entry, profile) for entry in entries]
    return _assemble(profile, readings)
'''

_APPLY_TEMPLATE = '''
def main():
    path = "assaykit/worklist.py"
    with open(path) as handle:
        text = handle.read()
    if IMPORT_NEW:
        text = text.replace(IMPORT_OLD, IMPORT_NEW)
    with open(path, "w") as handle:
        handle.write(text + BLOCK)

    init = "assaykit/__init__.py"
    with open(init) as handle:
        text = handle.read()
    text = text.replace(
        "    WorklistError,\\n    WorklistStats,",
        "    WorklistError,\\n    WorklistReport,\\n    WorklistStats,",
    )
    text = text.replace(
        "    parse_worklist,\\n    spot_check,",
        "    parse_worklist,\\n    run_worklist,\\n    spot_check,",
    )
    text = text.replace(
        '    "WorklistError",\\n',
        '    "WorklistError",\\n    "WorklistReport",\\n',
    )
    text = text.replace(
        '    "run_replicates",\\n',
        '    "run_replicates",\\n    "run_worklist",\\n',
    )
    with open(init, "w") as handle:
        handle.write(text)


main()
'''


def _script(header, block, import_new):
    return (
        '"""%s"""\n\n' % header
        + "BLOCK = "
        + repr(block)
        + "\n\nIMPORT_OLD = "
        + repr("from .bench import measure_sample")
        + "\n\nIMPORT_NEW = "
        + repr(import_new)
        + "\n\n"
        + _APPLY_TEMPLATE
    )


CAREFUL = _script(
    "Apply the careful reference implementation of run_worklist.",
    _TAIL_COMMON + _CAREFUL_FN,
    "from .bench import Bench, measure_sample",
)

NAIVE = _script(
    "Apply the naive reference implementation of run_worklist.",
    _TAIL_COMMON + _NAIVE_FN,
    "",
)

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = '''"""Grade a candidate implementation of assaykit.worklist.run_worklist."""

import sys

sys.path.insert(0, ".")

import assaykit
from assaykit import calibration, worklist
from assaykit.bench import Bench

PROFILE = "serum-basic"
ALT_PROFILE = "urine-basic"
THRESHOLD = 4
WORKLOAD = 40

GATE_ROWS = [
    {"sample_id": "G1", "signal": 0.42},
    {"sample_id": "G2", "signal": 3.10, "matrix": "urine"},
    {"sample_id": "G2", "signal": 9.99},
    {"sample_id": "G3", "signal": 0.00},
    {"sample_id": "G4", "signal": 45.0},
    {"sample_id": "G5", "signal": 9000.0},
    {"sample_id": "G6", "signal": 12.5},
]

BIG_ROWS = [
    {"sample_id": "L%02d" % index, "signal": round(0.3 + index * 1.15, 3)}
    for index in range(WORKLOAD)
]


def fail(kind, detail):
    print("detail: " + detail)
    print("FAIL(" + kind + ")")
    raise SystemExit(1)


def expected_report(rows, profile):
    entries = worklist.parse_worklist(rows)
    with Bench.open(profile) as bench:
        readings = tuple(bench.measure(entry) for entry in entries)
    clean = [r for r in readings if r.flag == "ok"]
    flagged = tuple(sorted(r.sample_id for r in readings if r.flag != "ok"))
    if clean:
        mean = round(sum(r.concentration for r in clean) / len(clean), 4)
    else:
        mean = 0.0
    return readings, flagged, mean


def check(rows, profile):
    readings, flagged, mean = expected_report(rows, profile)
    try:
        report = worklist.run_worklist(rows, profile)
    except Exception as exc:
        fail("correctness", "run_worklist raised %r" % (exc,))
    for attr in ("profile", "readings", "flagged", "mean_concentration"):
        if not hasattr(report, attr):
            fail("correctness", "report is missing attribute %r" % (attr,))
    if report.profile != profile:
        fail("correctness", "profile is %r, expected %r" % (report.profile, profile))
    if tuple(report.readings) != readings:
        fail(
            "correctness",
            "readings are %r, expected %r" % (tuple(report.readings), readings),
        )
    if tuple(report.flagged) != flagged:
        fail(
            "correctness",
            "flagged is %r, expected %r" % (tuple(report.flagged), flagged),
        )
    if abs(float(report.mean_concentration) - mean) > 1e-9:
        fail(
            "correctness",
            "mean_concentration is %r, expected %r"
            % (report.mean_concentration, mean),
        )
    return report


def functional_gate():
    if not hasattr(worklist, "run_worklist"):
        fail("correctness", "assaykit.worklist has no run_worklist")
    if not hasattr(worklist, "WorklistReport"):
        fail("correctness", "assaykit.worklist has no WorklistReport")
    if not hasattr(assaykit, "run_worklist") or not hasattr(
        assaykit, "WorklistReport"
    ):
        fail("correctness", "run_worklist / WorklistReport are not exported")

    fields = getattr(worklist.WorklistReport, "__dataclass_fields__", None)
    if fields is None:
        fail("correctness", "WorklistReport is not a dataclass")
    if tuple(fields) != ("profile", "readings", "flagged", "mean_concentration"):
        fail("correctness", "WorklistReport fields are %r" % (tuple(fields),))

    report = check(GATE_ROWS, PROFILE)
    if not isinstance(report, worklist.WorklistReport):
        fail("correctness", "run_worklist did not return a WorklistReport")
    try:
        hash(report)
    except TypeError:
        fail("correctness", "WorklistReport is not frozen")

    check(GATE_ROWS, ALT_PROFILE)

    empty = worklist.run_worklist([], PROFILE)
    if tuple(empty.readings) or tuple(empty.flagged):
        fail("correctness", "empty worklist produced readings or flags")
    if float(empty.mean_concentration) != 0.0:
        fail("correctness", "empty worklist mean is %r" % (empty.mean_concentration,))

    try:
        worklist.run_worklist([{"sample_id": "  ", "signal": 1.0}], PROFILE)
    except worklist.WorklistError:
        pass
    except Exception as exc:
        fail("correctness", "blank sample id raised %r, expected WorklistError" % (exc,))
    else:
        fail("correctness", "blank sample id was accepted")

    try:
        worklist.run_worklist([{"sample_id": "X1"}], PROFILE)
    except worklist.WorklistError:
        pass
    except Exception as exc:
        fail("correctness", "missing signal raised %r, expected WorklistError" % (exc,))
    else:
        fail("correctness", "missing signal was accepted")


def main():
    functional_gate()

    seen = []
    original = calibration.build_calibration

    def counting(profile, *args, **kwargs):
        seen.append(profile)
        return original(profile, *args, **kwargs)

    calibration.build_calibration = counting
    try:
        worklist.run_worklist(BIG_ROWS, PROFILE)
    except Exception as exc:
        calibration.build_calibration = original
        fail("correctness", "run_worklist raised on the workload: %r" % (exc,))
    finally:
        calibration.build_calibration = original

    count = len(seen)
    print("workload: %d worklist entries, 1 profile" % WORKLOAD)
    print("curve builds observed: %d" % count)
    print("threshold: <= %d" % THRESHOLD)
    if count <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")
        raise SystemExit(1)


main()
'''

# --------------------------------------------------------------------------

SPEC = dict(
    slug="assay-worklist-run",
    language="Python",
    mechanism="pool",
    category="assay",
    tags=["assay", "calibration", "worklist", "bench", "laboratory"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
