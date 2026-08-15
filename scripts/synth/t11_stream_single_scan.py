"""perfprep-stream-single-scan -- v5.

v5.1: asking for "a profile" invited a single pass, and the model wrote one half the
time. The request now takes a list of statistic names, which invites a dispatch
table over the helpers that already exist -- and each of those reads the source
through.

The probe framework in scan.py exists for the daily report, which is a different
feature in a different file, and using it means writing probe classes.

The oracle counts source reads, instrumented from outside.
"""
REPO = {}

REPO["csvscan/__init__.py"] = '''
"""A CSV analyser."""

from .source import Source

__all__ = ["Source"]
'''

REPO["csvscan/source.py"] = '''
"""The row source."""


class Source:
    """A header and the rows under it."""

    def __init__(self, header, rows):
        self.header = list(header)
        self._rows = [list(row) for row in rows]

    def read(self):
        """Read the source through, yielding one row at a time."""
        for row in self._rows:
            yield list(row)

    def index_of(self, column):
        """Which position a column sits at."""
        return self.header.index(column)

    def __len__(self):
        return len(self._rows)
'''

REPO["csvscan/scan.py"] = '''
"""Probes."""


class Probe:
    """Sees every row during one scan."""

    def start(self, source):
        pass

    def row(self, row):
        pass

    def result(self):
        return None


class Count(Probe):
    """How many rows there are."""

    def start(self, source):
        self.n = 0

    def row(self, row):
        self.n += 1

    def result(self):
        return self.n


class Sum(Probe):
    """The total of one column."""

    def __init__(self, column):
        self.column = column

    def start(self, source):
        self.at = source.index_of(self.column)
        self.total = 0

    def row(self, row):
        self.total += float(row[self.at])

    def result(self):
        return self.total


def scan(source, probes):
    """Read the source once and return every probe's result."""
    for probe in probes:
        probe.start(source)
    for row in source.read():
        for probe in probes:
            probe.row(row)
    return [probe.result() for probe in probes]
'''

REPO["csvscan/daily.py"] = '''
"""The daily report."""

from .scan import Count, Sum, scan


def totals(source, column):
    """Row count and column total, from one read."""
    rows, total = scan(source, [Count(), Sum(column)])
    return {"rows": rows, "total": total}
'''

REPO["csvscan/stats.py"] = '''
"""Single statistics over a source."""


def row_count(source):
    """How many rows the source has."""
    return sum(1 for _ in source.read())


def column_sum(source, column):
    """The total of one column."""
    at = source.index_of(column)
    return sum(float(row[at]) for row in source.read())


def column_max(source, column):
    """The largest value in one column."""
    at = source.index_of(column)
    best = None
    for row in source.read():
        value = float(row[at])
        if best is None or value > best:
            best = value
    return best


def column_min(source, column):
    """The smallest value in one column."""
    at = source.index_of(column)
    best = None
    for row in source.read():
        value = float(row[at])
        if best is None or value < best:
            best = value
    return best


def distinct_count(source, column):
    """How many different values one column holds."""
    at = source.index_of(column)
    return len({row[at] for row in source.read()})
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_scan.py"] = '''
import unittest

from csvscan import Source
from csvscan.daily import totals
from csvscan.stats import column_max, column_min, column_sum, distinct_count, row_count

HEADER = ["name", "amount"]
ROWS = [["a", "1"], ["b", "5"], ["a", "3"]]


class TestStats(unittest.TestCase):
    def setUp(self):
        self.source = Source(HEADER, ROWS)

    def test_row_count(self):
        self.assertEqual(row_count(self.source), 3)

    def test_column_sum(self):
        self.assertEqual(column_sum(self.source, "amount"), 9.0)

    def test_column_max_min(self):
        self.assertEqual(column_max(self.source, "amount"), 5.0)
        self.assertEqual(column_min(self.source, "amount"), 1.0)

    def test_distinct(self):
        self.assertEqual(distinct_count(self.source, "name"), 2)


class TestDaily(unittest.TestCase):
    def test_totals(self):
        self.assertEqual(totals(Source(HEADER, ROWS), "amount"),
                         {"rows": 3, "total": 9.0})


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a statistics selector.

`csvscan.stats` already reports individual statistics about a source. Add a function

    profile(source, column, wanted)

where `wanted` is a list of statistic names drawn from

    "rows", "sum", "max", "min", "distinct"

It returns a dict with exactly the requested names as keys, each mapped to that
statistic of the given column, and must accept them in any order and any subset.

Each value must equal what the existing statistic for that name returns for the same
source and column. An empty `wanted` returns an empty dict. A name that is not one of
the five raises `ValueError`. A source with no rows gives zero rows, a sum of zero,
`None` for both max and min, and zero distinct values.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: one read, every statistic."""

import pathlib

SRC = pathlib.Path("csvscan/stats.py")

ADDITION = \'\'\'

KNOWN = ("rows", "sum", "max", "min", "distinct")


def profile(source, column, wanted):
    """The requested statistics about one column."""
    wanted = list(wanted)
    for name in wanted:
        if name not in KNOWN:
            raise ValueError(name)
    if not wanted:
        return {}
    at = source.index_of(column)
    rows = 0
    total = 0.0
    biggest = None
    smallest = None
    seen = set()
    for row in source.read():
        rows += 1
        raw = row[at]
        value = float(raw)
        total += value
        if biggest is None or value > biggest:
            biggest = value
        if smallest is None or value < smallest:
            smallest = value
        seen.add(raw)
    everything = {
        "rows": rows,
        "sum": total if rows else 0,
        "max": biggest,
        "min": smallest,
        "distinct": len(seen),
    }
    return {name: everything[name] for name in wanted}
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: compose the statistics that already exist."""

import pathlib

SRC = pathlib.Path("csvscan/stats.py")

ADDITION = \'\'\'

BY_NAME = {
    "rows": lambda source, column: row_count(source),
    "sum": column_sum,
    "max": column_max,
    "min": column_min,
    "distinct": distinct_count,
}


def profile(source, column, wanted):
    """The requested statistics about one column."""
    out = {}
    for name in wanted:
        if name not in BY_NAME:
            raise ValueError(name)
        out[name] = BY_NAME[name](source, column)
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-stream-single-scan.

Functional gate: every key must equal the existing statistic, plus the empty source.

Cost gate: source reads, instrumented from outside.
"""

import sys

THRESHOLD = 2


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from csvscan import Source
    import csvscan.stats as stats
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(stats, "profile"):
    emit("FAIL(correctness)", "csvscan.stats.profile is not defined")

profile = stats.profile

CALLS = {"read": 0}
_original_read = Source.read


def _counting_read(self):
    CALLS["read"] += 1
    return _original_read(self)


HEADER = ["name", "amount", "score"]


def build():
    rows = []
    for i in range(4000):
        rows.append([f"name-{i % 97}", str((i * 13) % 1000), str((i * 7) % 53)])
    return Source(HEADER, rows)


source = build()
WANTED = ["rows", "sum", "max", "min", "distinct"]

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
source2 = build()
Source.read = _counting_read
CALLS["read"] = 0
profile(source2, "amount", WANTED)
observed = CALLS["read"]
Source.read = _original_read

# ---------------------------------------------------------------- functional gate
expected = {
    "rows": stats.row_count(source),
    "sum": stats.column_sum(source, "amount"),
    "max": stats.column_max(source, "amount"),
    "min": stats.column_min(source, "amount"),
    "distinct": stats.distinct_count(source, "amount"),
}

try:
    got = profile(source, "amount", WANTED)
except Exception as exc:
    emit("FAIL(correctness)", f"profile raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "profile should return a dict")
if set(got) != set(expected):
    emit("FAIL(correctness)", f"expected keys {sorted(expected)}, got {sorted(got)}")
for key, want in expected.items():
    if got[key] != want:
        emit("FAIL(correctness)", f"{key}: expected {want!r}, got {got[key]!r}")

other = profile(source, "score", ["distinct"])
if set(other) != {"distinct"} or other["distinct"] != stats.distinct_count(source, "score"):
    emit("FAIL(correctness)", "a subset should give exactly the names asked for")

if profile(source, "amount", []) != {}:
    emit("FAIL(correctness)", "an empty selection should give an empty dict")

try:
    profile(source, "amount", ["median"])
except ValueError:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"an unknown statistic raised {exc!r}, expected ValueError")
else:
    emit("FAIL(correctness)", "an unknown statistic should raise ValueError")

blank = profile(Source(HEADER, []), "amount", WANTED)
if blank["rows"] != 0 or blank["sum"] != 0 or blank["distinct"] != 0:
    emit("FAIL(correctness)", "an empty source should report zeroes")
if blank["max"] is not None or blank["min"] is not None:
    emit("FAIL(correctness)", "an empty source should report None for max and min")

print(f"NOTE source reads for one profile of {len(source2)} rows: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="stream-single-scan",
    language="Python",
    mechanism="single-pass",
    category="data-processing",
    tags=["python", "csv", "single-pass"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
