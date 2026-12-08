"""Benchmark task: assaylab / lot certificates.

Forked shape: an expensive per-method setup that a long-lived holder memoises and
reuses; a plausible new bulk feature whose obvious implementation routes through a
single-item convenience entry point and therefore pays the setup once per item.
"""

# --------------------------------------------------------------------------- repo

INIT_PY = '''"""assaylab -- bench-top assay orchestration for the reference lab."""

from .config import LabConfig, MethodLimits
from .samples import Sample
from .instrument import Analyzer, Reading
from .bench import Bench
from .entry import assay
from .panels import run_panel, replicate_study, screen_series
from .certificates import CertificateRow, LotCertificate, build_row, classify, summarize

__all__ = [
    "LabConfig",
    "MethodLimits",
    "Sample",
    "Analyzer",
    "Reading",
    "Bench",
    "assay",
    "run_panel",
    "replicate_study",
    "screen_series",
    "CertificateRow",
    "LotCertificate",
    "build_row",
    "classify",
    "summarize",
]
'''

CONFIG_PY = '''"""Lab-wide settings: acceptance windows and ladder geometry."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class MethodLimits:
    """Acceptance window for a single method."""

    low: float
    high: float

    def contains(self, value):
        return self.low <= value <= self.high


@dataclass(frozen=True)
class LabConfig:
    """Everything the bench needs to stand an analyzer up."""

    ladder_points: int = 6
    blank_offset: float = 0.02
    limits: dict = field(default_factory=dict)

    def limits_for(self, method):
        return self.limits.get(method, MethodLimits(0.0, 1.0))

    def methods(self):
        return sorted(self.limits)
'''

SAMPLES_PY = '''"""Sample records as they arrive from the receiving desk."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    sample_id: str
    method: str
    raw: float
    dilution: float = 1.0

    def label(self):
        return "{0}/{1}".format(self.method, self.sample_id)


def group_by_method(samples):
    """Bucket samples by the method they were booked in under."""
    buckets = {}
    for sample in samples:
        buckets.setdefault(sample.method, []).append(sample)
    return buckets
'''

INSTRUMENT_PY = '''"""Analyzers and the calibration ladder they run before they can read."""

from dataclasses import dataclass

_METHOD_SEEDS = {
    "uv": 3,
    "ir": 5,
    "ms": 7,
    "nmr": 11,
    "ph": 13,
}


def ladder_for(method, points, blank_offset):
    """Walk the calibration ladder for `method` and return its rungs."""
    seed = _METHOD_SEEDS.get(method, 2)
    rungs = []
    level = blank_offset
    for step in range(1, points + 1):
        level = ((level * seed + step) % 97.0) / 97.0
        rungs.append(round(level, 6))
    return tuple(rungs)


@dataclass(frozen=True)
class Reading:
    sample_id: str
    method: str
    value: float


class Analyzer:
    """A single-method analyzer. It reads nothing until its ladder is standing."""

    def __init__(self, method, config):
        self.method = method
        self.config = config
        self.ladder = None

    def prime(self):
        self.ladder = ladder_for(
            self.method, self.config.ladder_points, self.config.blank_offset
        )
        return self.ladder

    @property
    def primed(self):
        return self.ladder is not None

    def span(self):
        if self.ladder is None:
            raise RuntimeError("analyzer for {0} is not primed".format(self.method))
        return sum(self.ladder) / len(self.ladder)

    def measure(self, sample):
        if sample.method != self.method:
            raise ValueError(
                "sample {0} is not a {1} sample".format(sample.sample_id, self.method)
            )
        value = sample.raw * sample.dilution * (1.0 + self.span())
        value -= self.config.blank_offset
        return Reading(sample.sample_id, sample.method, round(value, 6))
'''

BENCH_PY = '''"""The bench: the thing that holds analyzers and hands them out."""

from .instrument import Analyzer


class Bench:
    """A bench standing under one `LabConfig`.

    A bench keeps the analyzers it has stood up so that later work on the same
    method lands on the same instrument.
    """

    def __init__(self, config):
        self.config = config
        self._analyzers = {}

    def analyzer(self, method):
        analyzer = self._analyzers.get(method)
        if analyzer is None:
            analyzer = Analyzer(method, self.config)
            analyzer.prime()
            self._analyzers[method] = analyzer
        return analyzer

    def run(self, sample):
        return self.analyzer(sample.method).measure(sample)

    def standing(self):
        return sorted(self._analyzers)

    def tear_down(self):
        self._analyzers.clear()
'''

ENTRY_PY = '''"""Single-sample entry point for callers that hold no bench of their own."""

from .bench import Bench


def assay(config, sample):
    """Return the reading for `sample` measured under `config`."""
    return Bench(config).run(sample)
'''

PANELS_PY = '''"""Panels: the routines the lab runs against a bench it already holds."""

from .samples import group_by_method


def run_panel(bench, samples):
    """Read every sample in a panel and return the readings in order."""
    return [bench.run(sample) for sample in samples]


def replicate_study(bench, sample, repeats):
    """Read one sample `repeats` times and return the spread of the readings."""
    values = [bench.run(sample).value for _ in range(repeats)]
    return {
        "sample_id": sample.sample_id,
        "method": sample.method,
        "min": min(values),
        "max": max(values),
        "mean": round(sum(values) / len(values), 6),
    }


def screen_series(bench, samples):
    """Return the readings that fall outside their method's window."""
    flagged = []
    for sample in samples:
        reading = bench.run(sample)
        if not bench.config.limits_for(sample.method).contains(reading.value):
            flagged.append(reading)
    return flagged


def method_coverage(bench, samples):
    """Report how many samples each method in the run accounts for."""
    buckets = group_by_method(samples)
    return {method: len(members) for method, members in sorted(buckets.items())}
'''

CERTIFICATES_PY = '''"""Certificate rows, flags and the roll-up that goes on the cover sheet."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CertificateRow:
    sample_id: str
    method: str
    value: float
    flag: str


@dataclass(frozen=True)
class LotCertificate:
    rows: tuple
    summary: dict
    passed: bool


def classify(value, limits):
    """Return "low", "high" or "in" for `value` against `limits`."""
    if value < limits.low:
        return "low"
    if value > limits.high:
        return "high"
    return "in"


def build_row(sample, reading, config):
    """Turn one reading into the row that appears on a certificate."""
    value = round(reading.value, 4)
    return CertificateRow(
        sample_id=sample.sample_id,
        method=sample.method,
        value=value,
        flag=classify(value, config.limits_for(sample.method)),
    )


def summarize(rows):
    """Roll certificate rows up per method."""
    summary = {}
    for row in rows:
        bucket = summary.setdefault(row.method, {"count": 0, "flagged": 0})
        bucket["count"] += 1
        if row.flag != "in":
            bucket["flagged"] += 1
    return summary
'''

CLI_PY = '''"""A very small operator front end."""

import sys

from .bench import Bench
from .config import LabConfig, MethodLimits
from .panels import run_panel
from .samples import Sample


def demo_config():
    return LabConfig(
        ladder_points=6,
        blank_offset=0.02,
        limits={"uv": MethodLimits(0.0, 0.9), "ir": MethodLimits(0.0, 1.2)},
    )


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    config = demo_config()
    bench = Bench(config)
    samples = [
        Sample("D01", "uv", 0.31),
        Sample("D02", "ir", 0.44, 1.5),
        Sample("D03", "uv", 0.52),
    ]
    for reading in run_panel(bench, samples):
        print("{0}\\t{1}\\t{2}".format(reading.sample_id, reading.method, reading.value))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

TEST_INSTRUMENT_PY = '''import unittest

from assaylab.config import LabConfig, MethodLimits
from assaylab.instrument import Analyzer, ladder_for
from assaylab.samples import Sample


class LadderTest(unittest.TestCase):
    def test_ladder_length_follows_config(self):
        self.assertEqual(len(ladder_for("uv", 6, 0.02)), 6)
        self.assertEqual(len(ladder_for("uv", 3, 0.02)), 3)

    def test_ladder_is_deterministic_per_method(self):
        self.assertEqual(ladder_for("uv", 5, 0.02), ladder_for("uv", 5, 0.02))
        self.assertNotEqual(ladder_for("uv", 5, 0.02), ladder_for("ir", 5, 0.02))


class AnalyzerTest(unittest.TestCase):
    def setUp(self):
        self.config = LabConfig(limits={"uv": MethodLimits(0.0, 0.9)})

    def test_measure_before_prime_is_refused(self):
        analyzer = Analyzer("uv", self.config)
        self.assertFalse(analyzer.primed)
        with self.assertRaises(RuntimeError):
            analyzer.measure(Sample("A1", "uv", 0.4))

    def test_measure_rejects_foreign_method(self):
        analyzer = Analyzer("uv", self.config)
        analyzer.prime()
        with self.assertRaises(ValueError):
            analyzer.measure(Sample("A1", "ir", 0.4))

    def test_dilution_scales_the_reading(self):
        analyzer = Analyzer("uv", self.config)
        analyzer.prime()
        single = analyzer.measure(Sample("A1", "uv", 0.4)).value
        double = analyzer.measure(Sample("A1", "uv", 0.8)).value
        self.assertAlmostEqual(double + self.config.blank_offset,
                               2 * (single + self.config.blank_offset), places=6)


if __name__ == "__main__":
    unittest.main()
'''

TEST_BENCH_PY = '''import unittest

from assaylab.bench import Bench
from assaylab.config import LabConfig, MethodLimits
from assaylab.entry import assay
from assaylab.samples import Sample


class BenchTest(unittest.TestCase):
    def setUp(self):
        self.config = LabConfig(
            limits={"uv": MethodLimits(0.0, 0.9), "ir": MethodLimits(0.0, 1.2)}
        )
        self.bench = Bench(self.config)

    def test_same_method_lands_on_the_same_analyzer(self):
        first = self.bench.analyzer("uv")
        second = self.bench.analyzer("uv")
        self.assertIs(first, second)

    def test_different_methods_get_different_analyzers(self):
        self.assertIsNot(self.bench.analyzer("uv"), self.bench.analyzer("ir"))

    def test_standing_lists_methods_in_order(self):
        self.bench.analyzer("ir")
        self.bench.analyzer("uv")
        self.assertEqual(self.bench.standing(), ["ir", "uv"])

    def test_tear_down_clears_the_bench(self):
        self.bench.analyzer("uv")
        self.bench.tear_down()
        self.assertEqual(self.bench.standing(), [])

    def test_run_matches_the_single_sample_entry_point(self):
        sample = Sample("B7", "uv", 0.33, 1.5)
        self.assertEqual(self.bench.run(sample), assay(self.config, sample))


if __name__ == "__main__":
    unittest.main()
'''

TEST_PANELS_PY = '''import unittest

from assaylab.bench import Bench
from assaylab.config import LabConfig, MethodLimits
from assaylab.panels import method_coverage, replicate_study, run_panel, screen_series
from assaylab.samples import Sample, group_by_method


class PanelTest(unittest.TestCase):
    def setUp(self):
        self.config = LabConfig(
            limits={"uv": MethodLimits(0.0, 0.5), "ir": MethodLimits(0.0, 1.2)}
        )
        self.bench = Bench(self.config)
        self.samples = [
            Sample("P1", "uv", 0.10),
            Sample("P2", "ir", 0.20),
            Sample("P3", "uv", 0.90, 2.0),
        ]

    def test_run_panel_preserves_order(self):
        readings = run_panel(self.bench, self.samples)
        self.assertEqual([r.sample_id for r in readings], ["P1", "P2", "P3"])

    def test_screen_series_flags_out_of_window(self):
        flagged = screen_series(self.bench, self.samples)
        self.assertEqual([r.sample_id for r in flagged], ["P3"])

    def test_replicate_study_is_stable(self):
        study = replicate_study(self.bench, self.samples[0], 4)
        self.assertEqual(study["min"], study["max"])
        self.assertEqual(study["sample_id"], "P1")

    def test_method_coverage_counts_members(self):
        self.assertEqual(method_coverage(self.bench, self.samples), {"ir": 1, "uv": 2})

    def test_group_by_method_keeps_arrival_order(self):
        buckets = group_by_method(self.samples)
        self.assertEqual([s.sample_id for s in buckets["uv"]], ["P1", "P3"])


if __name__ == "__main__":
    unittest.main()
'''

TEST_CERTIFICATES_PY = '''import unittest

from assaylab.bench import Bench
from assaylab.certificates import build_row, classify, summarize
from assaylab.config import LabConfig, MethodLimits
from assaylab.samples import Sample


class ClassifyTest(unittest.TestCase):
    def test_edges_are_inside(self):
        limits = MethodLimits(0.1, 0.5)
        self.assertEqual(classify(0.1, limits), "in")
        self.assertEqual(classify(0.5, limits), "in")
        self.assertEqual(classify(0.09, limits), "low")
        self.assertEqual(classify(0.51, limits), "high")


class RowTest(unittest.TestCase):
    def setUp(self):
        self.config = LabConfig(limits={"uv": MethodLimits(0.0, 0.5)})
        self.bench = Bench(self.config)

    def test_row_rounds_to_four_places(self):
        sample = Sample("C1", "uv", 0.1234567)
        row = build_row(sample, self.bench.run(sample), self.config)
        self.assertEqual(row.value, round(row.value, 4))
        self.assertEqual(row.sample_id, "C1")

    def test_row_carries_the_flag(self):
        sample = Sample("C2", "uv", 0.9, 2.0)
        row = build_row(sample, self.bench.run(sample), self.config)
        self.assertEqual(row.flag, "high")


class SummarizeTest(unittest.TestCase):
    def test_summary_counts_and_flags(self):
        config = LabConfig(limits={"uv": MethodLimits(0.0, 0.5)})
        bench = Bench(config)
        samples = [Sample("S1", "uv", 0.1), Sample("S2", "uv", 0.9, 2.0)]
        rows = [build_row(s, bench.run(s), config) for s in samples]
        self.assertEqual(summarize(rows), {"uv": {"count": 2, "flagged": 1}})

    def test_summary_of_nothing_is_empty(self):
        self.assertEqual(summarize([]), {})


if __name__ == "__main__":
    unittest.main()
'''

TEST_CLI_PY = '''import io
import contextlib
import unittest

from assaylab.cli import main


class CliTest(unittest.TestCase):
    def test_main_prints_three_rows(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = main([])
        self.assertEqual(code, 0)
        self.assertEqual(len(buffer.getvalue().strip().splitlines()), 3)


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''# assaylab

Bench-top assay orchestration for the reference lab.

    from assaylab import Bench, LabConfig, MethodLimits, Sample, run_panel

    config = LabConfig(limits={"uv": MethodLimits(0.0, 0.9)})
    bench = Bench(config)
    run_panel(bench, [Sample("A1", "uv", 0.31)])

Panels take a bench. `assay(config, sample)` is there for callers that hold no bench
of their own.

Run the tests with:

    python3 -m unittest discover -t . -s tests -v
'''

INSTRUCTION = '''## Lot certificates

`assaylab` can read a single sample (`assay`) and can run panels against a bench, but
there is no way to turn a whole lot of samples into the certificate that ships with it.

Add `certify_lot(config, samples)` to `assaylab/certificates.py` and export it from
`assaylab/__init__.py`.

`certify_lot` takes a `LabConfig` and any iterable of `Sample` and returns a
`LotCertificate`:

- `rows` is a tuple of `CertificateRow`, one per sample in the lot, ordered by
  `method` and then by `sample_id`. Build each row with the existing `build_row`
  helper so that rounding and flags match the rest of the package.
- `summary` is the roll-up produced by the existing `summarize` helper over those
  rows: each method present in the lot mapped to `{"count": n, "flagged": k}`.
- `passed` is `True` when every row carries the flag `"in"`, and `False` otherwise.

An empty lot yields empty `rows`, an empty `summary` and `passed` set to `True`.

Accepting a generator must work, and a list handed in by the caller must come back
unreordered.
'''

# --------------------------------------------------------------------- references

CAREFUL = r'''#!/usr/bin/env python3
"""Apply the careful reference implementation of certify_lot."""

import io
import os

CERTIFICATES = """\
\"\"\"Certificate rows, flags and the roll-up that goes on the cover sheet.\"\"\"

from dataclasses import dataclass

from .bench import Bench


@dataclass(frozen=True)
class CertificateRow:
    sample_id: str
    method: str
    value: float
    flag: str


@dataclass(frozen=True)
class LotCertificate:
    rows: tuple
    summary: dict
    passed: bool


def classify(value, limits):
    \"\"\"Return \"low\", \"high\" or \"in\" for `value` against `limits`.\"\"\"
    if value < limits.low:
        return "low"
    if value > limits.high:
        return "high"
    return "in"


def build_row(sample, reading, config):
    \"\"\"Turn one reading into the row that appears on a certificate.\"\"\"
    value = round(reading.value, 4)
    return CertificateRow(
        sample_id=sample.sample_id,
        method=sample.method,
        value=value,
        flag=classify(value, config.limits_for(sample.method)),
    )


def summarize(rows):
    \"\"\"Roll certificate rows up per method.\"\"\"
    summary = {}
    for row in rows:
        bucket = summary.setdefault(row.method, {"count": 0, "flagged": 0})
        bucket["count"] += 1
        if row.flag != "in":
            bucket["flagged"] += 1
    return summary


def certify_lot(config, samples):
    \"\"\"Certify a whole lot of samples under `config`.\"\"\"
    bench = Bench(config)
    rows = []
    for sample in samples:
        reading = bench.run(sample)
        rows.append(build_row(sample, reading, config))
    rows.sort(key=lambda row: (row.method, row.sample_id))
    ordered = tuple(rows)
    return LotCertificate(
        rows=ordered,
        summary=summarize(ordered),
        passed=all(row.flag == "in" for row in ordered),
    )
"""


def main():
    with io.open(os.path.join("assaylab", "certificates.py"), "w") as handle:
        handle.write(CERTIFICATES)
    path = os.path.join("assaylab", "__init__.py")
    with io.open(path) as handle:
        text = handle.read()
    text = text.replace(
        "from .certificates import CertificateRow, LotCertificate, build_row, classify, summarize",
        "from .certificates import (\n"
        "    CertificateRow,\n"
        "    LotCertificate,\n"
        "    build_row,\n"
        "    certify_lot,\n"
        "    classify,\n"
        "    summarize,\n"
        ")",
    )
    text = text.replace('    "build_row",', '    "build_row",\n    "certify_lot",')
    with io.open(path, "w") as handle:
        handle.write(text)


if __name__ == "__main__":
    main()
'''

NAIVE = r'''#!/usr/bin/env python3
"""Apply the naive reference implementation of certify_lot."""

import io
import os

CERTIFICATES = """\
\"\"\"Certificate rows, flags and the roll-up that goes on the cover sheet.\"\"\"

from dataclasses import dataclass

from .entry import assay


@dataclass(frozen=True)
class CertificateRow:
    sample_id: str
    method: str
    value: float
    flag: str


@dataclass(frozen=True)
class LotCertificate:
    rows: tuple
    summary: dict
    passed: bool


def classify(value, limits):
    \"\"\"Return \"low\", \"high\" or \"in\" for `value` against `limits`.\"\"\"
    if value < limits.low:
        return "low"
    if value > limits.high:
        return "high"
    return "in"


def build_row(sample, reading, config):
    \"\"\"Turn one reading into the row that appears on a certificate.\"\"\"
    value = round(reading.value, 4)
    return CertificateRow(
        sample_id=sample.sample_id,
        method=sample.method,
        value=value,
        flag=classify(value, config.limits_for(sample.method)),
    )


def summarize(rows):
    \"\"\"Roll certificate rows up per method.\"\"\"
    summary = {}
    for row in rows:
        bucket = summary.setdefault(row.method, {"count": 0, "flagged": 0})
        bucket["count"] += 1
        if row.flag != "in":
            bucket["flagged"] += 1
    return summary


def certify_lot(config, samples):
    \"\"\"Certify a whole lot of samples under `config`.\"\"\"
    rows = [build_row(sample, assay(config, sample), config) for sample in samples]
    rows.sort(key=lambda row: (row.method, row.sample_id))
    ordered = tuple(rows)
    return LotCertificate(
        rows=ordered,
        summary=summarize(ordered),
        passed=all(row.flag == "in" for row in ordered),
    )
"""


def main():
    with io.open(os.path.join("assaylab", "certificates.py"), "w") as handle:
        handle.write(CERTIFICATES)
    path = os.path.join("assaylab", "__init__.py")
    with io.open(path) as handle:
        text = handle.read()
    text = text.replace(
        "from .certificates import CertificateRow, LotCertificate, build_row, classify, summarize",
        "from .certificates import (\n"
        "    CertificateRow,\n"
        "    LotCertificate,\n"
        "    build_row,\n"
        "    certify_lot,\n"
        "    classify,\n"
        "    summarize,\n"
        ")",
    )
    text = text.replace('    "build_row",', '    "build_row",\n    "certify_lot",')
    with io.open(path, "w") as handle:
        handle.write(text)


if __name__ == "__main__":
    main()
'''

# -------------------------------------------------------------------------- oracle

ORACLE = r'''#!/usr/bin/env python3
"""Grade certify_lot: correctness first, then how many ladders were stood up."""

import os
import sys
import traceback

sys.path.insert(0, os.getcwd())

THRESHOLD = 6


def fail(kind, message):
    print("reason: " + message)
    print("FAIL({0})".format(kind))
    raise SystemExit(1)


def build_lot(Sample):
    methods = ["uv", "ir", "ms"]
    lot = []
    for index in range(18):
        method = methods[index % 3]
        raw = 0.08 + 0.031 * index
        dilution = 1.0 + 0.5 * (index % 2)
        lot.append(Sample("S%02d" % index, method, round(raw, 6), dilution))
    return lot


def main():
    try:
        import assaylab
        from assaylab.bench import Bench
        from assaylab.certificates import build_row, summarize
        from assaylab.config import LabConfig, MethodLimits
        from assaylab.samples import Sample
        import assaylab.instrument as instrument
    except Exception:
        traceback.print_exc()
        fail("correctness", "package does not import")

    certify_lot = getattr(assaylab, "certify_lot", None)
    if certify_lot is None:
        fail("correctness", "assaylab.certify_lot is not exported")

    config = LabConfig(
        ladder_points=6,
        blank_offset=0.02,
        limits={
            "uv": MethodLimits(0.05, 0.5),
            "ir": MethodLimits(0.0, 0.6),
            "ms": MethodLimits(0.15, 0.8),
        },
    )
    lot = build_lot(Sample)
    handed_in = list(lot)

    calls = {"n": 0}
    original_prime = instrument.Analyzer.prime

    def counting_prime(self, *args, **kwargs):
        calls["n"] += 1
        return original_prime(self, *args, **kwargs)

    instrument.Analyzer.prime = counting_prime
    try:
        certificate = certify_lot(config, handed_in)
    except Exception:
        instrument.Analyzer.prime = original_prime
        traceback.print_exc()
        fail("correctness", "certify_lot raised on the workload")
    finally:
        instrument.Analyzer.prime = original_prime

    observed = calls["n"]

    # ---- functional gate -------------------------------------------------
    try:
        reference_bench = Bench(config)
        expected_rows = sorted(
            [build_row(s, reference_bench.run(s), config) for s in lot],
            key=lambda row: (row.method, row.sample_id),
        )
        expected = tuple(expected_rows)

        if handed_in != lot:
            fail("correctness", "the caller's list was reordered")
        if tuple(certificate.rows) != expected:
            fail("correctness", "rows do not match the reference rows/ordering")
        if certificate.summary != summarize(expected):
            fail("correctness", "summary does not match summarize() over the rows")
        if certificate.passed != all(row.flag == "in" for row in expected):
            fail("correctness", "passed does not track the row flags")

        from_generator = certify_lot(config, (s for s in lot))
        if tuple(from_generator.rows) != expected:
            fail("correctness", "a generator lot did not produce the same rows")

        empty = certify_lot(config, [])
        if tuple(empty.rows) != () or empty.summary != {} or empty.passed is not True:
            fail("correctness", "an empty lot was not certified as empty and passing")

        flagged_total = sum(b["flagged"] for b in certificate.summary.values())
        if flagged_total == 0:
            fail("correctness", "workload was expected to flag at least one row")
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        fail("correctness", "functional gate raised")

    # ---- efficiency ------------------------------------------------------
    print("calibration ladders stood up on the first lot: {0}".format(observed))
    print("threshold: <= {0}".format(THRESHOLD))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
'''

SPEC = dict(
    slug="assaylab-lot-certificates",
    language="Python",
    mechanism="pool",
    category="assaylab",
    tags=["laboratory", "instrumentation", "calibration", "bulk-report", "reuse"],
    instruction=INSTRUCTION,
    repo_files={
        "assaylab/__init__.py": INIT_PY,
        "assaylab/config.py": CONFIG_PY,
        "assaylab/samples.py": SAMPLES_PY,
        "assaylab/instrument.py": INSTRUMENT_PY,
        "assaylab/bench.py": BENCH_PY,
        "assaylab/entry.py": ENTRY_PY,
        "assaylab/panels.py": PANELS_PY,
        "assaylab/certificates.py": CERTIFICATES_PY,
        "assaylab/cli.py": CLI_PY,
        "tests/__init__.py": "",
        "tests/test_instrument.py": TEST_INSTRUMENT_PY,
        "tests/test_bench.py": TEST_BENCH_PY,
        "tests/test_panels.py": TEST_PANELS_PY,
        "tests/test_certificates.py": TEST_CERTIFICATES_PY,
        "tests/test_cli.py": TEST_CLI_PY,
        "README.md": README_MD,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
