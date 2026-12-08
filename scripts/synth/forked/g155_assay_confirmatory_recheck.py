"""Benchmark task: assaylab -- confirmatory recheck report.

Forked contract (from the apache/spark broadcast regression):
a calibration set is compiled once per run and handed to every sample;
the new report's obvious implementation compiles it per sample instead.
"""

# --------------------------------------------------------------------------
# repository files (pre-change)
# --------------------------------------------------------------------------

INIT_PY = '''"""assaylab -- calibration, grading and reporting for bench assay runs."""

from . import standards
from . import bands
from . import curves
from . import matrix
from . import grading
from . import reports
from . import intake
from . import fixtures

__all__ = [
    "standards",
    "bands",
    "curves",
    "matrix",
    "grading",
    "reports",
    "intake",
    "fixtures",
]

__version__ = "0.9.3"
'''


STANDARDS_PY = '''"""Raw calibrator readings held for each bench."""


class UnknownBench(KeyError):
    """Raised when a bench has no calibrator set on file."""


_LEVELS = (0.0, 1.0, 2.5, 5.0, 10.0, 20.0, 40.0, 80.0)

_RESPONSE = {
    "bench-a": {"alt": (4.0, 5.0), "crp": (25.0, 5.0), "tsh": (60.0, 5.0), "k": (8.0, 5.0)},
    "bench-b": {"alt": (3.6, 7.5), "crp": (22.0, 4.0), "tsh": (55.0, 6.0), "k": (7.4, 3.0)},
    "bench-c": {"alt": (4.4, 4.0), "crp": (27.5, 6.0), "tsh": (64.0, 4.5), "k": (8.6, 6.0)},
}

# tiny fixed lot-to-lot drift, one entry per level, applied to every analyte
_DRIFT = (0.0, 0.12, -0.09, 0.15, -0.2, 0.25, -0.3, 0.4)


def _build(bench_id):
    points = []
    for analyte, (slope, intercept) in sorted(_RESPONSE[bench_id].items()):
        for index, level in enumerate(_LEVELS):
            points.append(
                {
                    "analyte": analyte,
                    "level": level,
                    "signal": intercept + slope * level + _DRIFT[index],
                }
            )
    return points


def bench_ids():
    """Every bench with a calibrator set on file."""
    return sorted(_RESPONSE)


def raw_points(bench_id):
    """Calibrator readings for one bench, as a list of plain dicts."""
    if bench_id not in _RESPONSE:
        raise UnknownBench(bench_id)
    return _build(bench_id)


def levels():
    """The nominal calibrator levels, in ascending order."""
    return list(_LEVELS)
'''


BANDS_PY = '''"""Reporting bands for each banded analyte."""

_BANDS = {
    "alt": (12.0, 48.0),
    "crp": (1.0, 8.0),
    "tsh": (0.4, 4.0),
    "k": (3.5, 5.2),
}

UNBANDED = "unbanded"


def banded_analytes():
    """Analytes that carry a reporting band."""
    return sorted(_BANDS)


def limits(analyte):
    """The (low, high) cut points for one analyte, or None."""
    pair = _BANDS.get(analyte)
    return None if pair is None else tuple(pair)


def band_for(analyte, value):
    """Place a concentration into its reporting band."""
    pair = _BANDS.get(analyte)
    if pair is None:
        return UNBANDED
    low, high = pair
    if value < low:
        return "low"
    if value > high:
        return "high"
    return "normal"
'''


CURVES_PY = '''"""Calibration curves compiled from a bench calibrator set."""

from . import standards

_REFINEMENTS = 6


class Curve(object):
    """A straight calibration line for one analyte."""

    __slots__ = ("analyte", "slope", "intercept", "floor")

    def __init__(self, analyte, slope, intercept, floor=0.0):
        self.analyte = analyte
        self.slope = slope
        self.intercept = intercept
        self.floor = floor

    def concentration(self, signal):
        """Read a raw signal back as a concentration."""
        if self.slope == 0.0:
            return self.floor
        value = (signal - self.intercept) / self.slope
        return value if value > self.floor else self.floor

    def signal(self, concentration):
        """The signal a given concentration would produce."""
        return self.intercept + self.slope * concentration

    def __repr__(self):
        return "Curve(%r, slope=%.6f, intercept=%.6f)" % (
            self.analyte,
            self.slope,
            self.intercept,
        )


def _fit(pairs):
    weights = [1.0] * len(pairs)
    slope = 0.0
    intercept = 0.0
    for _pass in range(_REFINEMENTS):
        total = sum(weights)
        if total <= 0.0:
            break
        mean_x = sum(w * x for w, (x, _y) in zip(weights, pairs)) / total
        mean_y = sum(w * y for w, (_x, y) in zip(weights, pairs)) / total
        numerator = sum(w * (x - mean_x) * (y - mean_y) for w, (x, y) in zip(weights, pairs))
        denominator = sum(w * (x - mean_x) ** 2 for w, (x, _y) in zip(weights, pairs))
        if denominator == 0.0:
            break
        slope = numerator / denominator
        intercept = mean_y - slope * mean_x
        residuals = [abs(y - (slope * x + intercept)) for (x, y) in pairs]
        scale = max(residuals)
        if scale <= 0.0:
            break
        weights = [1.0 / (1.0 + (r / scale) ** 2) for r in residuals]
    return slope, intercept


def compile_curves(bench_id):
    """Compile one calibration curve per analyte held by a bench."""
    grouped = {}
    for point in standards.raw_points(bench_id):
        grouped.setdefault(point["analyte"], []).append((point["level"], point["signal"]))
    compiled = {}
    for analyte, pairs in sorted(grouped.items()):
        slope, intercept = _fit(pairs)
        compiled[analyte] = Curve(analyte, slope, intercept)
    return compiled


def curve_table(compiled):
    """Flatten compiled curves into rows for display."""
    return [
        {"analyte": analyte, "slope": curve.slope, "intercept": curve.intercept}
        for analyte, curve in sorted(compiled.items())
    ]
'''


MATRIX_PY = '''"""Per-matrix handling rules."""

_CONFIRM = {
    "serum": 2.0,
    "plasma": 2.5,
    "urine": 5.0,
    "saline": 1.0,
}

_RECOVERY_TARGET = {
    "serum": 0.95,
    "plasma": 0.93,
    "urine": 0.88,
    "saline": 1.0,
}


def known_matrices():
    """Every matrix with handling rules on file."""
    return sorted(_CONFIRM)


def confirm_factor(matrix_name):
    """The dilution a confirmatory read uses for this matrix."""
    return _CONFIRM.get(matrix_name, 1.0)


def recovery_target(matrix_name):
    """The expected recovery fraction for this matrix."""
    return _RECOVERY_TARGET.get(matrix_name, 1.0)
'''


GRADING_PY = '''"""Turning raw sample readings into banded results."""

from . import bands
from . import curves


def grade_with(sample, compiled, dilution=1.0):
    """Grade one sample against already compiled curves."""
    values = {}
    placed = {}
    for analyte, signal in sorted(sample["readings"].items()):
        curve = compiled.get(analyte)
        if curve is None:
            continue
        value = round(curve.concentration(signal) * dilution, 6)
        values[analyte] = value
        placed[analyte] = bands.band_for(analyte, value)
    return {
        "sample_id": sample["sample_id"],
        "matrix": sample["matrix"],
        "dilution": dilution,
        "values": values,
        "bands": placed,
    }


def grade_sample(sample, bench_id, dilution=1.0):
    """Grade one sample on a bench."""
    return grade_with(sample, curves.compile_curves(bench_id), dilution)


def grade_run(samples, bench_id, dilution=1.0):
    """Grade a whole run on a bench."""
    compiled = curves.compile_curves(bench_id)
    return [grade_with(sample, compiled, dilution) for sample in samples]


def off_band(graded):
    """Analytes in a graded result that are not in the normal band."""
    return sorted(a for a, band in graded["bands"].items() if band not in ("normal", bands.UNBANDED))
'''


REPORTS_PY = '''"""Reports assembled over a graded run."""

from . import curves
from . import grading
from . import matrix

BAND_ORDER = ("low", "normal", "high", "unbanded")


def run_summary(samples, bench_id):
    """Per-analyte band counts across a run."""
    counts = {}
    for graded in grading.grade_run(samples, bench_id):
        for analyte, band in graded["bands"].items():
            counts.setdefault(analyte, dict.fromkeys(BAND_ORDER, 0))
            counts[analyte][band] += 1
    return {analyte: dict(rows) for analyte, rows in sorted(counts.items())}


def band_rollup(samples, bench_id):
    """Sample ids grouped by the bands they landed in."""
    rollup = dict((band, []) for band in BAND_ORDER)
    for graded in grading.grade_run(samples, bench_id):
        for band in sorted(set(graded["bands"].values())):
            rollup[band].append(graded["sample_id"])
    return rollup


def recovery_audit(samples, bench_id):
    """Recovery of each sample once its matrix handling has been applied."""
    compiled = curves.compile_curves(bench_id)
    rows = []
    for sample in samples:
        factor = matrix.confirm_factor(sample["matrix"])
        graded = grading.grade_with(sample, compiled, factor)
        target = matrix.recovery_target(sample["matrix"])
        total = sum(graded["values"].values())
        rows.append(
            {
                "sample_id": sample["sample_id"],
                "matrix": sample["matrix"],
                "recovery": round(total * target, 6),
                "off_band": grading.off_band(graded),
            }
        )
    return rows


def worklist(samples, bench_id):
    """Samples that need a bench review, in run order."""
    return [
        graded["sample_id"]
        for graded in grading.grade_run(samples, bench_id)
        if grading.off_band(graded)
    ]
'''


INTAKE_PY = '''"""Single sample intake checks."""

from . import grading


def bench_check(sample, bench_id):
    """Check one sample as it arrives at a bench."""
    graded = grading.grade_sample(sample, bench_id)
    return {
        "sample_id": sample["sample_id"],
        "matrix": sample["matrix"],
        "flagged": grading.off_band(graded),
    }


def accept(sample):
    """Whether a sample carries enough detail to be graded."""
    return bool(sample.get("sample_id")) and bool(sample.get("readings"))
'''


FIXTURES_PY = '''"""A small run used by the tests and the demo notebook."""

MATRICES = ("serum", "urine", "saline", "plasma")


def demo_run(count=8):
    """A deterministic run of graded-ready samples."""
    samples = []
    for index in range(count):
        samples.append(
            {
                "sample_id": "D%03d" % (index + 1),
                "matrix": MATRICES[index % len(MATRICES)],
                "readings": {
                    "alt": 45.0 + 7.0 * index,
                    "crp": 18.0 + 11.0 * index,
                    "tsh": 25.0 + 13.0 * index,
                    "k": 32.0 + 4.0 * index,
                },
            }
        )
    return samples
'''


TESTS_PY = '''"""Tests for assaylab."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from assaylab import bands, curves, fixtures, grading, intake, matrix, reports, standards


class StandardsTest(unittest.TestCase):
    def test_bench_ids(self):
        self.assertEqual(standards.bench_ids(), ["bench-a", "bench-b", "bench-c"])

    def test_points_cover_every_level(self):
        points = standards.raw_points("bench-a")
        self.assertEqual(len(points), 4 * len(standards.levels()))

    def test_unknown_bench(self):
        with self.assertRaises(standards.UnknownBench):
            standards.raw_points("bench-z")


class CurveTest(unittest.TestCase):
    def test_round_trip(self):
        compiled = curves.compile_curves("bench-a")
        for analyte, curve in compiled.items():
            self.assertAlmostEqual(curve.concentration(curve.signal(12.0)), 12.0, places=6)

    def test_floor(self):
        curve = curves.Curve("alt", 4.0, 5.0)
        self.assertEqual(curve.concentration(-100.0), 0.0)

    def test_table(self):
        table = curves.curve_table(curves.compile_curves("bench-b"))
        self.assertEqual([row["analyte"] for row in table], bands.banded_analytes())


class BandTest(unittest.TestCase):
    def test_placement(self):
        self.assertEqual(bands.band_for("alt", 5.0), "low")
        self.assertEqual(bands.band_for("alt", 30.0), "normal")
        self.assertEqual(bands.band_for("alt", 90.0), "high")

    def test_unbanded(self):
        self.assertEqual(bands.band_for("mystery", 1.0), bands.UNBANDED)


class GradingTest(unittest.TestCase):
    def setUp(self):
        self.samples = fixtures.demo_run()

    def test_run_matches_sample_by_sample(self):
        run = grading.grade_run(self.samples, "bench-a")
        one_by_one = [grading.grade_sample(s, "bench-a") for s in self.samples]
        self.assertEqual(run, one_by_one)

    def test_dilution_scales(self):
        plain = grading.grade_sample(self.samples[0], "bench-a")
        doubled = grading.grade_sample(self.samples[0], "bench-a", 2.0)
        for analyte, value in plain["values"].items():
            self.assertAlmostEqual(doubled["values"][analyte], value * 2.0, places=5)

    def test_grade_with_is_the_same(self):
        compiled = curves.compile_curves("bench-a")
        self.assertEqual(
            grading.grade_with(self.samples[2], compiled, 5.0),
            grading.grade_sample(self.samples[2], "bench-a", 5.0),
        )


class MatrixTest(unittest.TestCase):
    def test_factors(self):
        self.assertEqual(matrix.confirm_factor("urine"), 5.0)
        self.assertEqual(matrix.confirm_factor("saline"), 1.0)
        self.assertEqual(matrix.confirm_factor("nonesuch"), 1.0)


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.samples = fixtures.demo_run()

    def test_summary_counts(self):
        summary = reports.run_summary(self.samples, "bench-a")
        self.assertEqual(sorted(summary), bands.banded_analytes())
        for rows in summary.values():
            self.assertEqual(sum(rows.values()), len(self.samples))

    def test_rollup_ids(self):
        rollup = reports.band_rollup(self.samples, "bench-a")
        self.assertEqual(sorted(rollup), sorted(reports.BAND_ORDER))

    def test_recovery_audit(self):
        rows = reports.recovery_audit(self.samples, "bench-a")
        self.assertEqual([r["sample_id"] for r in rows], [s["sample_id"] for s in self.samples])
        for row in rows:
            self.assertGreaterEqual(row["recovery"], 0.0)

    def test_worklist_is_a_subset(self):
        ids = set(s["sample_id"] for s in self.samples)
        self.assertTrue(set(reports.worklist(self.samples, "bench-a")) <= ids)


class IntakeTest(unittest.TestCase):
    def test_bench_check(self):
        sample = fixtures.demo_run(1)[0]
        checked = intake.bench_check(sample, "bench-a")
        self.assertEqual(checked["sample_id"], sample["sample_id"])
        self.assertTrue(intake.accept(sample))

    def test_reject_empty(self):
        self.assertFalse(intake.accept({"sample_id": "", "readings": {}}))


if __name__ == "__main__":
    unittest.main()
'''


README_MD = '''# assaylab

Calibration and grading for bench assay runs.

- `standards` -- calibrator readings held for each bench
- `curves` -- compiles one calibration line per analyte
- `bands` -- places a concentration into its reporting band
- `matrix` -- per-matrix handling rules
- `grading` -- grades samples against compiled curves
- `reports` -- reports assembled over a graded run
- `intake` -- single sample checks at the bench

Run the tests with `python3 -m unittest discover -s tests`.
'''


# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = '''## Confirmatory recheck report

Benches re-read a sample at a confirmatory dilution when the first read is
questioned. The dilution depends on the sample's matrix, so two samples in the
same run can be re-read differently. Reviewers currently work this out by hand.

Add `recheck_report(samples, bench_id)` to `assaylab/reports.py`.

For every sample in `samples`, in the order given, compare the bands the sample
lands in on a plain read (dilution `1.0`) with the bands it lands in on a
confirmatory read at `matrix.confirm_factor(sample["matrix"])`. Report the
analytes whose band is not the same in both reads.

Return a list with one entry per sample:

```python
{
    "sample_id": "S001",
    "confirm_factor": 2.0,
    "shifts": [
        {"analyte": "alt", "band": "normal", "confirm_band": "high"},
    ],
}
```

- `confirm_factor` is the matrix's confirmatory dilution.
- `shifts` lists only the analytes whose band differs between the two reads,
  sorted by analyte name. `band` is from the plain read, `confirm_band` from
  the confirmatory read.
- A sample with no differing analyte still gets an entry, with `shifts` set to
  an empty list.
- Analytes the bench holds no curve for are not graded and never appear.

Grading rules, band placement and matrix handling are unchanged; the new report
must agree with the existing ones about what band a read lands in.
'''


# --------------------------------------------------------------------------
# reference implementations (self-applying scripts)
# --------------------------------------------------------------------------

CAREFUL = '''import os

PATH = os.path.join("assaylab", "reports.py")

BLOCK = """def recheck_report(samples, bench_id):
    \\"\\"\\"Analytes whose band moves between a plain and a confirmatory read.\\"\\"\\"
    compiled = curves.compile_curves(bench_id)
    rows = []
    for sample in samples:
        factor = matrix.confirm_factor(sample["matrix"])
        plain = grading.grade_with(sample, compiled)
        confirmed = grading.grade_with(sample, compiled, factor)
        shifts = []
        for analyte in sorted(plain["bands"]):
            before = plain["bands"][analyte]
            after = confirmed["bands"][analyte]
            if before != after:
                shifts.append(
                    {"analyte": analyte, "band": before, "confirm_band": after}
                )
        rows.append(
            {
                "sample_id": sample["sample_id"],
                "confirm_factor": factor,
                "shifts": shifts,
            }
        )
    return rows
"""

text = open(PATH).read()
marker = "\\n\\ndef recheck_report"
if marker in text:
    text = text.split(marker)[0]
open(PATH, "w").write(text.rstrip() + "\\n\\n\\n" + BLOCK)
print("applied careful reference to " + PATH)
'''


NAIVE = '''import os

PATH = os.path.join("assaylab", "reports.py")

BLOCK = """def recheck_report(samples, bench_id):
    \\"\\"\\"Analytes whose band moves between a plain and a confirmatory read.\\"\\"\\"
    rows = []
    for sample in samples:
        factor = matrix.confirm_factor(sample["matrix"])
        plain = grading.grade_sample(sample, bench_id)
        confirmed = grading.grade_sample(sample, bench_id, factor)
        shifts = []
        for analyte in sorted(plain["bands"]):
            before = plain["bands"][analyte]
            after = confirmed["bands"][analyte]
            if before != after:
                shifts.append(
                    {"analyte": analyte, "band": before, "confirm_band": after}
                )
        rows.append(
            {
                "sample_id": sample["sample_id"],
                "confirm_factor": factor,
                "shifts": shifts,
            }
        )
    return rows
"""

text = open(PATH).read()
marker = "\\n\\ndef recheck_report"
if marker in text:
    text = text.split(marker)[0]
open(PATH, "w").write(text.rstrip() + "\\n\\n\\n" + BLOCK)
print("applied naive reference to " + PATH)
'''


# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = '''"""Oracle for assay-confirmatory-recheck.

Run with python3 from the repository root.
"""

import os
import subprocess
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 2
MATRICES = ("serum", "urine", "saline", "plasma")


def workload():
    samples = []
    for index in range(24):
        samples.append(
            {
                "sample_id": "S%03d" % (index + 1),
                "matrix": MATRICES[index % len(MATRICES)],
                "readings": {
                    "alt": 40.0 + 6.0 * index,
                    "crp": 20.0 + 9.0 * index,
                    "tsh": 30.0 + 11.0 * index,
                    "k": 30.0 + 3.0 * index,
                    "unknown_marker": 12.0 + index,
                },
            }
        )
    return samples


def fail(kind, detail):
    print("detail: " + detail)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def expected_rows(samples, bench_id):
    from assaylab import curves, grading, matrix

    compiled = curves.compile_curves(bench_id)
    rows = []
    for sample in samples:
        factor = matrix.confirm_factor(sample["matrix"])
        plain = grading.grade_with(sample, compiled)
        confirmed = grading.grade_with(sample, compiled, factor)
        shifts = []
        for analyte in sorted(plain["bands"]):
            if plain["bands"][analyte] != confirmed["bands"][analyte]:
                shifts.append(
                    {
                        "analyte": analyte,
                        "band": plain["bands"][analyte],
                        "confirm_band": confirmed["bands"][analyte],
                    }
                )
        rows.append(
            {
                "sample_id": sample["sample_id"],
                "confirm_factor": factor,
                "shifts": shifts,
            }
        )
    return rows


COUNT_CHILD = """
import os, sys
sys.path.insert(0, os.getcwd())
import assaylab
from assaylab import reports, standards

MATRICES = ("serum", "urine", "saline", "plasma")
samples = []
for index in range(24):
    samples.append({
        "sample_id": "S%03d" % (index + 1),
        "matrix": MATRICES[index % len(MATRICES)],
        "readings": {
            "alt": 40.0 + 6.0 * index,
            "crp": 20.0 + 9.0 * index,
            "tsh": 30.0 + 11.0 * index,
            "k": 30.0 + 3.0 * index,
            "unknown_marker": 12.0 + index,
        },
    })

hits = []
original = standards.raw_points

def counted(bench_id):
    hits.append(bench_id)
    return original(bench_id)

standards.raw_points = counted
reports.recheck_report(samples, "bench-a")
standards.raw_points = original
print("COUNT=%d" % len(hits))
"""


def main():
    samples = workload()

    tests = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"],
        capture_output=True,
        text=True,
    )
    if tests.returncode != 0:
        fail("correctness", "existing tests fail:\\n" + tests.stdout + tests.stderr)

    try:
        from assaylab import reports
    except Exception as exc:
        fail("correctness", "cannot import assaylab.reports: %r" % (exc,))

    if not hasattr(reports, "recheck_report"):
        fail("correctness", "assaylab.reports.recheck_report is missing")

    try:
        observed = reports.recheck_report(samples, "bench-a")
    except Exception as exc:
        fail("correctness", "recheck_report raised %r" % (exc,))

    wanted = expected_rows(samples, "bench-a")

    if not isinstance(observed, list) or len(observed) != len(wanted):
        fail("correctness", "expected %d rows, got %r" % (len(wanted), observed))

    for got, want in zip(observed, wanted):
        if not isinstance(got, dict):
            fail("correctness", "row is not a dict: %r" % (got,))
        if got.get("sample_id") != want["sample_id"]:
            fail("correctness", "sample_id %r != %r" % (got.get("sample_id"), want["sample_id"]))
        if got.get("confirm_factor") != want["confirm_factor"]:
            fail(
                "correctness",
                "%s confirm_factor %r != %r"
                % (want["sample_id"], got.get("confirm_factor"), want["confirm_factor"]),
            )
        got_shifts = got.get("shifts")
        if not isinstance(got_shifts, list):
            fail("correctness", "%s shifts is not a list" % want["sample_id"])
        normalised = [
            {
                "analyte": s.get("analyte"),
                "band": s.get("band"),
                "confirm_band": s.get("confirm_band"),
            }
            for s in got_shifts
        ]
        if normalised != want["shifts"]:
            fail(
                "correctness",
                "%s shifts %r != %r" % (want["sample_id"], normalised, want["shifts"]),
            )

    if not any(row["shifts"] for row in wanted):
        fail("correctness", "workload produced no band shifts; oracle is degenerate")

    child = subprocess.run(
        [sys.executable, "-c", COUNT_CHILD], capture_output=True, text=True
    )
    if child.returncode != 0:
        fail("correctness", "instrumented run failed:\\n" + child.stdout + child.stderr)

    count = None
    for line in child.stdout.splitlines():
        if line.startswith("COUNT="):
            count = int(line.split("=", 1)[1])
    if count is None:
        fail("correctness", "instrumented run produced no count:\\n" + child.stdout)

    print("calibrator set loads on first report: %d" % count)
    print("threshold: %d" % THRESHOLD)

    if count <= THRESHOLD:
        print("PASS(efficient)")
        sys.exit(0)
    print("FAIL(regressed)")
    sys.exit(1)


main()
'''


# --------------------------------------------------------------------------
# spec
# --------------------------------------------------------------------------

SPEC = dict(
    slug="assay-confirmatory-recheck",
    language="Python",
    mechanism="batch",
    category="assay",
    tags=[
        "calibration",
        "batching",
        "per-item-recompute",
        "shared-precompute",
        "reporting",
        "laboratory",
    ],
    instruction=INSTRUCTION,
    repo_files={
        "assaylab/__init__.py": INIT_PY,
        "assaylab/standards.py": STANDARDS_PY,
        "assaylab/bands.py": BANDS_PY,
        "assaylab/curves.py": CURVES_PY,
        "assaylab/matrix.py": MATRIX_PY,
        "assaylab/grading.py": GRADING_PY,
        "assaylab/reports.py": REPORTS_PY,
        "assaylab/intake.py": INTAKE_PY,
        "assaylab/fixtures.py": FIXTURES_PY,
        "tests/test_assaylab.py": TESTS_PY,
        "README.md": README_MD,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
