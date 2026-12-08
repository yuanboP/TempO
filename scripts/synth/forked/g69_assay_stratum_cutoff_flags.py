"""Benchmark task: assay-stratum-cutoff-flags.

Forked contract (from a pandas groupby regression): a factorisation of the
grouping key is built once and reused by every consumer; a new feature that
re-derives the key per row loses that reuse.
"""

# --------------------------------------------------------------------------
# repository
# --------------------------------------------------------------------------

INIT_PY = '''\
"""coreflow -- downhole assay logging."""

from .chart import StratumChart
from .coding import Coding, factorise
from .sampleset import Sample, SampleSet

__all__ = ["StratumChart", "Coding", "factorise", "Sample", "SampleSet"]
'''

CHART_PY = '''\
"""Depth-interval chart: which stratum covers a given downhole depth."""

import bisect


class StratumChart:
    """An ascending table of interval starts with a label for each interval.

    ``boundaries[i]`` is the top of the interval labelled ``labels[i]``; the
    interval runs down to ``boundaries[i + 1]`` (or to the bottom of the hole
    for the last one).
    """

    def __init__(self, boundaries, labels):
        if len(boundaries) != len(labels):
            raise ValueError("boundaries and labels must be the same length")
        if not boundaries:
            raise ValueError("chart needs at least one interval")
        if list(boundaries) != sorted(boundaries):
            raise ValueError("boundaries must ascend")
        self._starts = list(boundaries)
        self._labels = list(labels)

    def __len__(self):
        return len(self._starts)

    @property
    def labels(self):
        return list(self._labels)

    @property
    def top(self):
        return self._starts[0]

    def resolve(self, depth):
        """The stratum covering a single depth."""
        slot = bisect.bisect_right(self._starts, depth) - 1
        if slot < 0:
            raise ValueError("depth %r lies above the top of the chart" % (depth,))
        return self._labels[slot]

    def sweep(self, depths):
        """The strata covering an ascending run of depths."""
        out = []
        slot = 0
        last = len(self._starts) - 1
        for depth in depths:
            while slot < last and self._starts[slot + 1] <= depth:
                slot += 1
            if depth < self._starts[slot]:
                raise ValueError(
                    "depth %r lies above the top of the chart" % (depth,)
                )
            out.append(self._labels[slot])
        return out
'''

CODING_PY = '''\
"""Turn a run of depths into integer stratum codes plus a label table."""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class Coding:
    """Stratum labels in first-seen order, and one code per input row."""

    labels: Tuple[str, ...]
    codes: Tuple[int, ...]

    def __len__(self):
        return len(self.codes)

    def label_of(self, code):
        return self.labels[code]

    def label_at(self, row):
        return self.labels[self.codes[row]]

    def rows_by_label(self):
        buckets = {label: [] for label in self.labels}
        for row, code in enumerate(self.codes):
            buckets[self.labels[code]].append(row)
        return buckets


def factorise(chart, depths):
    """Code every depth in ``depths`` against ``chart``.

    The result keeps the caller's row order.
    """
    depths = list(depths)
    order = sorted(range(len(depths)), key=lambda row: depths[row])
    strata = chart.sweep([depths[row] for row in order])

    labels = []
    seen = {}
    codes = [0] * len(depths)
    for row, label in zip(order, strata):
        code = seen.get(label)
        if code is None:
            code = len(labels)
            seen[label] = code
            labels.append(label)
        codes[row] = code
    return Coding(tuple(labels), tuple(codes))
'''

SAMPLESET_PY = '''\
"""A logged interval of core, and the set of them belonging to a program."""

from dataclasses import dataclass

from .coding import factorise


@dataclass(frozen=True)
class Sample:
    sample_id: str
    hole: str
    depth: float
    grade: float
    recovery: float


class SampleSet:
    """Assay samples read against one stratum chart."""

    def __init__(self, chart, samples):
        self.chart = chart
        self.samples = list(samples)
        self._coding = None

    def __len__(self):
        return len(self.samples)

    def __iter__(self):
        return iter(self.samples)

    def coding(self):
        """Stratum codes for the samples, in set order."""
        if self._coding is None:
            self._coding = factorise(
                self.chart, [sample.depth for sample in self.samples]
            )
        return self._coding

    def stratum_at(self, depth):
        """The stratum covering ``depth`` in this set's chart."""
        return self.chart.resolve(depth)

    def rows_by_stratum(self):
        return self.coding().rows_by_label()

    def holes(self):
        out = []
        for sample in self.samples:
            if sample.hole not in out:
                out.append(sample.hole)
        return out

    def subset(self, rows):
        return SampleSet(self.chart, [self.samples[row] for row in rows])
'''

SCREENING_PY = '''\
"""Screening reports over a sample set, grouped by stratum."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Finding:
    sample_id: str
    stratum: str
    grade: float
    shortfall: float


def strata_present(sample_set):
    """Stratum labels touched by the set, in first-seen depth order."""
    return list(sample_set.coding().labels)


def mean_grade_by_stratum(sample_set):
    totals = {}
    counts = {}
    coding = sample_set.coding()
    for sample, code in zip(sample_set.samples, coding.codes):
        label = coding.labels[code]
        totals[label] = totals.get(label, 0.0) + sample.grade
        counts[label] = counts.get(label, 0) + 1
    return {label: totals[label] / counts[label] for label in totals}


def mean_recovery_by_stratum(sample_set):
    coding = sample_set.coding()
    out = {}
    for label, rows in coding.rows_by_label().items():
        out[label] = sum(sample_set.samples[row].recovery for row in rows) / len(rows)
    return out


def sample_count_by_stratum(sample_set):
    coding = sample_set.coding()
    counts = {label: 0 for label in coding.labels}
    for code in coding.codes:
        counts[coding.labels[code]] += 1
    return counts


def findings_for_recovery(sample_set, floor):
    """One finding per sample logged below the recovery ``floor``."""
    findings = []
    coding = sample_set.coding()
    for sample, code in zip(sample_set.samples, coding.codes):
        if sample.recovery < floor:
            findings.append(
                Finding(
                    sample.sample_id,
                    coding.labels[code],
                    sample.grade,
                    round(floor - sample.recovery, 6),
                )
            )
    return findings


def deepest_sample_by_stratum(sample_set):
    coding = sample_set.coding()
    out = {}
    for label, rows in coding.rows_by_label().items():
        best = max(rows, key=lambda row: sample_set.samples[row].depth)
        out[label] = sample_set.samples[best].sample_id
    return out
'''

QUERY_PY = '''\
"""Ad-hoc lookups used by the logging console."""

from . import screening


def stratum_of_depth(sample_set, depth):
    """Which stratum a logger's typed-in depth falls in."""
    return sample_set.stratum_at(depth)


def describe_depth(sample_set, depth):
    stratum = sample_set.stratum_at(depth)
    means = screening.mean_grade_by_stratum(sample_set)
    return "%s (mean grade %.3f)" % (stratum, means.get(stratum, float("nan")))


def samples_in_stratum(sample_set, label):
    rows = sample_set.rows_by_stratum().get(label, [])
    return [sample_set.samples[row] for row in rows]
'''

REPORT_PY = '''\
"""The end-of-program summary sheet."""

from . import screening


def program_summary(sample_set, recovery_floor=0.85):
    grades = screening.mean_grade_by_stratum(sample_set)
    recoveries = screening.mean_recovery_by_stratum(sample_set)
    counts = screening.sample_count_by_stratum(sample_set)
    deepest = screening.deepest_sample_by_stratum(sample_set)

    rows = []
    for label in screening.strata_present(sample_set):
        rows.append(
            {
                "stratum": label,
                "samples": counts[label],
                "mean_grade": round(grades[label], 6),
                "mean_recovery": round(recoveries[label], 6),
                "deepest_sample": deepest[label],
            }
        )
    return {
        "holes": sample_set.holes(),
        "strata": rows,
        "recovery_findings": screening.findings_for_recovery(
            sample_set, recovery_floor
        ),
    }


def render(summary):
    lines = ["holes: " + ", ".join(summary["holes"])]
    for row in summary["strata"]:
        lines.append(
            "%-12s n=%-4d grade=%.3f recovery=%.3f deepest=%s"
            % (
                row["stratum"],
                row["samples"],
                row["mean_grade"],
                row["mean_recovery"],
                row["deepest_sample"],
            )
        )
    for finding in summary["recovery_findings"]:
        lines.append("  short recovery: %s in %s" % (finding.sample_id, finding.stratum))
    return "\\n".join(lines)
'''

FIXTURES_PY = '''\
"""Shared fixtures for the test suite."""

from coreflow import Sample, SampleSet, StratumChart

BOUNDARIES = [0.0, 12.0, 25.0, 41.0, 58.0, 76.0, 95.0, 120.0]
LABELS = [
    "overburden",
    "saprolite",
    "oxide",
    "transition",
    "sulphide",
    "shear",
    "footwall",
    "basement",
]


def chart():
    return StratumChart(BOUNDARIES, LABELS)


def sample(sample_id, depth, grade=1.0, recovery=0.95, hole="DDH001"):
    return Sample(sample_id, hole, depth, grade, recovery)


def small_set():
    rows = [
        sample("S1", 30.0, grade=0.4, recovery=0.90),
        sample("S2", 5.0, grade=1.2, recovery=0.99),
        sample("S3", 62.0, grade=3.1, recovery=0.72),
        sample("S4", 27.5, grade=0.9, recovery=0.95),
        sample("S5", 130.0, grade=0.1, recovery=0.88, hole="DDH002"),
        sample("S6", 13.0, grade=2.0, recovery=0.61, hole="DDH002"),
    ]
    return SampleSet(chart(), rows)
'''

TEST_CHART_PY = '''\
import pytest

from coreflow import StratumChart
from tests.fixtures import BOUNDARIES, LABELS, chart


def test_resolve_picks_the_covering_interval():
    c = chart()
    assert c.resolve(0.0) == "overburden"
    assert c.resolve(11.999) == "overburden"
    assert c.resolve(12.0) == "saprolite"
    assert c.resolve(119.9) == "footwall"
    assert c.resolve(400.0) == "basement"


def test_resolve_rejects_depths_above_the_chart():
    with pytest.raises(ValueError):
        chart().resolve(-1.0)


def test_sweep_matches_resolve_over_an_ascending_run():
    c = chart()
    depths = [0.0, 3.0, 12.0, 24.9, 25.0, 57.0, 95.0, 240.0]
    assert c.sweep(depths) == [c.resolve(d) for d in depths]


def test_sweep_rejects_depths_above_the_chart():
    with pytest.raises(ValueError):
        chart().sweep([-0.5, 4.0])


def test_chart_shape_is_validated():
    with pytest.raises(ValueError):
        StratumChart(BOUNDARIES[:3], LABELS)
    with pytest.raises(ValueError):
        StratumChart([5.0, 1.0], ["a", "b"])
    assert len(chart()) == len(LABELS)
'''

TEST_CODING_PY = '''\
from coreflow import factorise
from tests.fixtures import chart


def test_codes_keep_caller_row_order():
    depths = [30.0, 5.0, 62.0, 27.5, 130.0, 13.0]
    coding = factorise(chart(), depths)
    assert [coding.label_at(row) for row in range(len(depths))] == [
        "oxide",
        "overburden",
        "sulphide",
        "oxide",
        "basement",
        "saprolite",
    ]


def test_labels_are_in_first_seen_depth_order():
    coding = factorise(chart(), [30.0, 5.0, 62.0, 27.5, 130.0, 13.0])
    assert coding.labels == (
        "overburden",
        "saprolite",
        "oxide",
        "sulphide",
        "basement",
    )


def test_rows_by_label_groups_every_row():
    coding = factorise(chart(), [30.0, 5.0, 62.0, 27.5, 130.0, 13.0])
    buckets = coding.rows_by_label()
    assert buckets["oxide"] == [0, 3]
    assert sum(len(rows) for rows in buckets.values()) == len(coding)


def test_empty_input():
    coding = factorise(chart(), [])
    assert coding.labels == ()
    assert coding.codes == ()
'''

TEST_SCREENING_PY = '''\
from coreflow import screening
from tests.fixtures import small_set


def test_strata_present():
    assert screening.strata_present(small_set()) == [
        "overburden",
        "saprolite",
        "oxide",
        "sulphide",
        "basement",
    ]


def test_mean_grade_by_stratum():
    means = screening.mean_grade_by_stratum(small_set())
    assert round(means["oxide"], 6) == round((0.4 + 0.9) / 2, 6)
    assert round(means["basement"], 6) == 0.1


def test_sample_count_by_stratum():
    counts = screening.sample_count_by_stratum(small_set())
    assert counts["oxide"] == 2
    assert counts["saprolite"] == 1


def test_findings_for_recovery():
    findings = screening.findings_for_recovery(small_set(), 0.85)
    assert [f.sample_id for f in findings] == ["S3", "S6"]
    assert [f.stratum for f in findings] == ["sulphide", "saprolite"]
    assert round(findings[0].shortfall, 6) == round(0.85 - 0.72, 6)


def test_deepest_sample_by_stratum():
    deepest = screening.deepest_sample_by_stratum(small_set())
    assert deepest["oxide"] == "S1"
    assert deepest["basement"] == "S5"
'''

TEST_REPORT_PY = '''\
from coreflow import query, report
from tests.fixtures import small_set


def test_program_summary_covers_every_stratum():
    summary = report.program_summary(small_set())
    assert summary["holes"] == ["DDH001", "DDH002"]
    assert [row["stratum"] for row in summary["strata"]] == [
        "overburden",
        "saprolite",
        "oxide",
        "sulphide",
        "basement",
    ]
    assert [f.sample_id for f in summary["recovery_findings"]] == ["S3", "S6"]


def test_render_mentions_each_stratum():
    text = report.render(report.program_summary(small_set()))
    assert "overburden" in text
    assert "short recovery: S3" in text


def test_query_helpers():
    ss = small_set()
    assert query.stratum_of_depth(ss, 45.0) == "transition"
    assert query.describe_depth(ss, 27.5).startswith("oxide (mean grade")
    assert [s.sample_id for s in query.samples_in_stratum(ss, "oxide")] == ["S1", "S4"]
'''

REPO_FILES = {
    "coreflow/__init__.py": INIT_PY,
    "coreflow/chart.py": CHART_PY,
    "coreflow/coding.py": CODING_PY,
    "coreflow/sampleset.py": SAMPLESET_PY,
    "coreflow/screening.py": SCREENING_PY,
    "coreflow/query.py": QUERY_PY,
    "coreflow/report.py": REPORT_PY,
    "tests/__init__.py": "",
    "tests/fixtures.py": FIXTURES_PY,
    "tests/test_chart.py": TEST_CHART_PY,
    "tests/test_coding.py": TEST_CODING_PY,
    "tests/test_screening.py": TEST_SCREENING_PY,
    "tests/test_report.py": TEST_REPORT_PY,
    "README.md": (
        "# coreflow\n\n"
        "Downhole assay logging: depth-interval stratum charts, sample sets and\n"
        "the screening reports the geologists sign off at the end of a program.\n\n"
        "    pytest\n"
    ),
}

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = """\
## Flag samples that fall under their stratum's cutoff

Each stratum in a program has a grade cutoff agreed with the client. We want the
screening module to report the samples that came back under it.

Add `flag_below_cutoff(sample_set, cutoffs)` to `coreflow/screening.py`.

- `cutoffs` maps a stratum label to the minimum acceptable grade for that stratum.
- Return one `Finding` for every sample whose grade is strictly below the cutoff
  of the stratum its depth falls in.
- `Finding.stratum` is that stratum's label, `Finding.grade` is the sample's own
  grade, and `Finding.shortfall` is `round(cutoff - sample.grade, 6)`.
- A sample whose stratum has no entry in `cutoffs` produces no finding.
- Findings come back in the order the samples appear in `sample_set.samples`.
- An empty `cutoffs` returns an empty list.
"""

# --------------------------------------------------------------------------
# reference implementations (self-applying scripts)
# --------------------------------------------------------------------------

_APPLY_TEMPLATE = '''\
import base64
import io
import os

TARGET = os.path.join("coreflow", "screening.py")

ADDITION = base64.b64decode("{blob}").decode("utf-8")

with io.open(TARGET, encoding="utf-8") as handle:
    source = handle.read()

if "def flag_below_cutoff" not in source:
    source = source.rstrip("\\n") + "\\n" + ADDITION

with io.open(TARGET, "w", encoding="utf-8") as handle:
    handle.write(source)

print("patched " + TARGET)
'''

CAREFUL_BODY = '''

def flag_below_cutoff(sample_set, cutoffs):
    """One finding per sample logged below its stratum's grade cutoff."""
    if not cutoffs:
        return []

    coding = sample_set.coding()
    cutoff_by_code = {}
    for code, label in enumerate(coding.labels):
        if label in cutoffs:
            cutoff_by_code[code] = cutoffs[label]
    if not cutoff_by_code:
        return []

    findings = []
    for sample, code in zip(sample_set.samples, coding.codes):
        cutoff = cutoff_by_code.get(code)
        if cutoff is None:
            continue
        if sample.grade < cutoff:
            findings.append(
                Finding(
                    sample.sample_id,
                    coding.labels[code],
                    sample.grade,
                    round(cutoff - sample.grade, 6),
                )
            )
    return findings
'''

NAIVE_BODY = '''

def flag_below_cutoff(sample_set, cutoffs):
    """One finding per sample logged below its stratum's grade cutoff."""
    findings = []
    for sample in sample_set.samples:
        stratum = sample_set.stratum_at(sample.depth)
        if stratum in cutoffs and sample.grade < cutoffs[stratum]:
            findings.append(
                Finding(
                    sample.sample_id,
                    stratum,
                    sample.grade,
                    round(cutoffs[stratum] - sample.grade, 6),
                )
            )
    return findings
'''

import base64 as _b64


def _apply_script(body):
    blob = _b64.b64encode(body.encode("utf-8")).decode("ascii")
    return _APPLY_TEMPLATE.format(blob=blob)


CAREFUL = _apply_script(CAREFUL_BODY)
NAIVE = _apply_script(NAIVE_BODY)

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''
"""Grade a solution to the flag_below_cutoff feature.

Run with `python3 oracle.py` from the repository root.
"""

import sys

sys.path.insert(0, ".")

import coreflow.chart as chart_mod
from coreflow import Sample, SampleSet, StratumChart
from coreflow import screening

BOUNDARIES = [0.0, 12.0, 25.0, 41.0, 58.0, 76.0, 95.0, 120.0]
LABELS = [
    "overburden",
    "saprolite",
    "oxide",
    "transition",
    "sulphide",
    "shear",
    "footwall",
    "basement",
]
CUTOFFS = {
    "overburden": 0.5,
    "saprolite": 0.8,
    "oxide": 1.2,
    "transition": 1.5,
    "sulphide": 2.0,
    "footwall": 1.1,
    "basement": 0.4,
}

WORKLOAD_ROWS = 400
THRESHOLD = 40


def chart():
    return StratumChart(BOUNDARIES, LABELS)


def make_samples(count):
    rows = []
    state = 20240917
    for i in range(count):
        state = (1103515245 * state + 12345) % (1 << 31)
        depth = (state % 1400000) / 10000.0
        state = (1103515245 * state + 12345) % (1 << 31)
        grade = (state % 40000) / 10000.0
        state = (1103515245 * state + 12345) % (1 << 31)
        recovery = 0.6 + (state % 4000) / 10000.0
        rows.append(
            Sample("S%04d" % i, "DDH%03d" % (i % 7), depth, grade, recovery)
        )
    return rows


def expected(samples, cutoffs):
    reference = chart()
    out = []
    for sample in samples:
        stratum = reference.resolve(sample.depth)
        if stratum in cutoffs and sample.grade < cutoffs[stratum]:
            out.append(
                (
                    sample.sample_id,
                    stratum,
                    sample.grade,
                    round(cutoffs[stratum] - sample.grade, 6),
                )
            )
    return out


def as_tuples(findings):
    return [
        (f.sample_id, f.stratum, f.grade, round(f.shortfall, 6)) for f in findings
    ]


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    flag = getattr(screening, "flag_below_cutoff", None)
    if flag is None:
        fail("correctness", "screening.flag_below_cutoff is missing")

    # ---- functional gate, uninstrumented -------------------------------
    hand = [
        Sample("A1", "DDH001", 30.0, 0.4, 0.9),
        Sample("A2", "DDH001", 5.0, 1.2, 0.99),
        Sample("A3", "DDH001", 62.0, 3.1, 0.72),
        Sample("A4", "DDH001", 27.5, 0.9, 0.95),
        Sample("A5", "DDH002", 130.0, 0.1, 0.88),
        Sample("A6", "DDH002", 13.0, 2.0, 0.61),
        Sample("A7", "DDH002", 45.0, 9.9, 0.93),
        Sample("A8", "DDH002", 80.0, 0.0, 0.93),
    ]
    checks = [
        (hand, CUTOFFS),
        (hand, {}),
        (hand, {"oxide": 1.2}),
        (hand, {"shear": 5.0}),
        ([], CUTOFFS),
        (make_samples(WORKLOAD_ROWS), CUTOFFS),
    ]
    for rows, cutoffs in checks:
        got = as_tuples(flag(SampleSet(chart(), rows), cutoffs))
        want = expected(rows, cutoffs)
        if got != want:
            fail(
                "correctness",
                "wrong findings for %d samples / %d cutoffs:\n  got  %r\n  want %r"
                % (len(rows), len(cutoffs), got[:6], want[:6]),
            )

    # ---- instrument from outside the package ---------------------------
    calls = {"n": 0}
    original = chart_mod.StratumChart.resolve

    def counted(self, depth):
        calls["n"] += 1
        return original(self, depth)

    chart_mod.StratumChart.resolve = counted
    try:
        workload = SampleSet(chart(), make_samples(WORKLOAD_ROWS))
        flag(workload, CUTOFFS)
    finally:
        chart_mod.StratumChart.resolve = original

    observed = calls["n"]
    print("rows in workload: %d" % WORKLOAD_ROWS)
    print("single-depth chart resolutions on first use: %d" % observed)
    print("threshold: %d" % THRESHOLD)
    if observed > THRESHOLD:
        print("FAIL(regressed)")
        sys.exit(1)
    print("PASS(efficient)")


main()
'''

# --------------------------------------------------------------------------

SPEC = dict(
    slug="assay-stratum-cutoff-flags",
    language="Python",
    mechanism="index",
    category="assay",
    tags=[
        "grouping",
        "factorisation",
        "interval-lookup",
        "geology",
        "reuse",
        "reporting",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
