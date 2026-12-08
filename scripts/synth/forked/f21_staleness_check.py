"""perfprep-tarifflow-quote-book -- forked from OpenTelemetry's lookup-CSV reload.

The real regression, upstream: the contrib lookup processor keeps its parsed CSV and
reloads only when the file's stamp has moved -- checking the stamp is cheap, re-reading
and re-parsing is not, and the existing lookup path checks first. The feature added a
new lookup entry point that re-read the file on every call, turning a map read into a
file parse per span.

What is kept: the contract. The source is expensive to read, the parsed copy is kept,
the source can say cheaply whether it has moved, and the existing path asks before
re-reading; a feature that reloads per item pays the read per item.

What is replaced: no telemetry, no CSV, no processors. This is a freight-tariff package.
A `Table` holds parsed rates and refreshes only when the source's revision has moved;
the quoting path refreshes once and then reads.

The trap at the edit site: `fresh_table(source)` is already in the module being edited
and reads the source -- correctly, because `snapshot(source)` next to it must return
what is in the source right now, whatever any table holds.

The oracle counts source reads, instrumented from outside.
"""
REPO = {}

REPO["tarifflow/__init__.py"] = '''
"""A freight-tariff package."""

from .source import Source, UnknownBand
from .table import Table

__all__ = ["Source", "UnknownBand", "Table"]
'''

REPO["tarifflow/source.py"] = '''
"""The tariff source."""


class UnknownBand(KeyError):
    """Raised for a band the tariff does not price."""


class Source:
    """Where tariff lines come from."""

    def __init__(self, lines=None):
        self.lines = list(lines or [])
        self.revision = 0
        self.reads = 0

    def publish(self, lines):
        """Replace the tariff and move the revision."""
        self.lines = list(lines)
        self.revision += 1
        return self.revision

    def stamp(self):
        """Which revision the source is on."""
        return self.revision

    def read(self):
        """Every tariff line, parsed."""
        self.reads += 1
        out = []
        for line in self.lines:
            band, _, rate = line.partition("=")
            out.append((band.strip(), float(rate)))
        return out
'''

REPO["tarifflow/table.py"] = '''
"""The parsed tariff table."""

from .source import UnknownBand


class Table:
    """Parsed rates, refreshed only when the source has moved."""

    def __init__(self, source):
        self.source = source
        self.rates = {}
        self.stamp = None
        self.refresh()

    def refresh(self):
        """Reload the rates if, and only if, the source has moved."""
        stamp = self.source.stamp()
        if stamp == self.stamp:
            return False
        self.rates = dict(self.source.read())
        self.stamp = stamp
        return True

    def rate(self, band):
        try:
            return self.rates[band]
        except KeyError:
            raise UnknownBand(band) from None

    def prices(self, band):
        return band in self.rates

    def bands(self):
        return list(self.rates)
'''

REPO["tarifflow/quoting.py"] = '''
"""The quoting path."""

from .source import UnknownBand


def quote(table, order):
    """What one order costs."""
    return round(table.rate(order["band"]) * order["weight"], 2)


def book(table, orders):
    """Quote a book of orders against one refresh."""
    table.refresh()
    out = []
    for order in orders:
        try:
            out.append(quote(table, order))
        except UnknownBand:
            out.append(None)
    return out


def total(table, orders):
    """What a book of orders costs altogether."""
    return round(sum(v for v in book(table, orders) if v is not None), 2)
'''

REPO["tarifflow/desk.py"] = '''
"""The quoting desk."""

from .table import Table


def fresh_table(source):
    """A table holding what the source says right now."""
    return Table(source)


def snapshot(source):
    """The rates the source says right now, whatever any table holds."""
    return dict(source.read())


def moved(table):
    """Whether the source has moved since the table last looked."""
    return table.source.stamp() != table.stamp
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_tarifflow.py"] = '''
import unittest

from tarifflow import Source, Table, UnknownBand
from tarifflow.desk import fresh_table, moved, snapshot
from tarifflow.quoting import book, quote, total

LINES = ["a=1.5", "b=2.0", "c=0.25"]


def source():
    return Source(LINES)


class TestSource(unittest.TestCase):
    def test_read(self):
        self.assertEqual(dict(source().read())["b"], 2.0)

    def test_publish_moves_the_stamp(self):
        s = source()
        before = s.stamp()
        s.publish(["a=9"])
        self.assertNotEqual(s.stamp(), before)


class TestTable(unittest.TestCase):
    def test_rate(self):
        self.assertEqual(Table(source()).rate("a"), 1.5)

    def test_unknown(self):
        with self.assertRaises(UnknownBand):
            Table(source()).rate("z")

    def test_refresh_reports_nothing_moved(self):
        t = Table(source())
        self.assertFalse(t.refresh())

    def test_refresh_reloads_when_the_source_moves(self):
        s = source()
        t = Table(s)
        s.publish(["a=9.0"])
        self.assertTrue(t.refresh())
        self.assertEqual(t.rate("a"), 9.0)

    def test_bands(self):
        self.assertEqual(sorted(Table(source()).bands()), ["a", "b", "c"])


class TestQuoting(unittest.TestCase):
    def test_quote(self):
        self.assertEqual(quote(Table(source()), {"band": "a", "weight": 4}), 6.0)

    def test_book_skips_unknown(self):
        orders = [{"band": "a", "weight": 2}, {"band": "z", "weight": 1}]
        self.assertEqual(book(Table(source()), orders), [3.0, None])

    def test_total(self):
        self.assertEqual(total(Table(source()), [{"band": "b", "weight": 3}]), 6.0)


class TestDesk(unittest.TestCase):
    def test_fresh_table(self):
        self.assertEqual(fresh_table(source()).rate("c"), 0.25)

    def test_snapshot(self):
        self.assertEqual(snapshot(source())["a"], 1.5)

    def test_moved(self):
        s = source()
        t = Table(s)
        self.assertFalse(moved(t))
        s.publish(["a=1"])
        self.assertTrue(moved(t))


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a quote run to the desk module.

`tarifflow.desk` can already build a table holding what a source says right now, take a
snapshot of a source, and say whether a source has moved since a table last looked. Add
a function

    quote_run(table, orders)

which returns what each order costs, in the order the orders were given, each exactly
what `quote(table, order)` returns for that order once the table is up to date with its
source.

An order whose band the tariff does not price is reported as `None` and does not stop
the run. An empty order list returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: refresh once, the way the quoting path does."""

import pathlib

SRC = pathlib.Path("tarifflow/desk.py")

ADDITION = \'\'\'

def quote_run(table, orders):
    """What each order of a run costs."""
    from .quoting import quote
    from .source import UnknownBand

    table.refresh()
    out = []
    for order in orders:
        try:
            out.append(quote(table, order))
        except UnknownBand:
            out.append(None)
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: over the fresh_table() this module already provides."""

import pathlib

SRC = pathlib.Path("tarifflow/desk.py")

ADDITION = \'\'\'

def quote_run(table, orders):
    """What each order of a run costs."""
    from .quoting import quote
    from .source import UnknownBand

    out = []
    for order in orders:
        current = fresh_table(table.source)
        try:
            out.append(quote(current, order))
        except UnknownBand:
            out.append(None)
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-tarifflow-quote-book.

Functional gate: one figure per order in order, agreeing with the package's own
single-order quote, unpriced bands reported as None, the run picking up a tariff that
moved before it started, and the empty run.

Cost gate: source reads, instrumented from outside. The source can say cheaply which
revision it is on and the table reloads only when that has moved, which is what the
quoting path already relies on.
"""

import sys

THRESHOLD = 6


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from tarifflow import Source, Table
    import tarifflow.desk as desk
    import tarifflow.quoting as quoting
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(desk, "quote_run"):
    emit("FAIL(correctness)", "tarifflow.desk.quote_run is not defined")

quote_run = desk.quote_run

CALLS = {"read": 0}
_original_read = Source.read


def _counting_read(self):
    CALLS["read"] += 1
    return _original_read(self)


BANDS = [f"band{i}" for i in range(120)]
LINES = [f"{b}={round(0.5 + i * 0.05, 3)}" for i, b in enumerate(BANDS)]

ORDERS = []
for i in range(900):
    band = BANDS[i % len(BANDS)] if i % 9 else f"unpriced{i % 4}"
    ORDERS.append({"band": band, "weight": 1 + (i % 40)})


def build():
    source = Source(LINES)
    table = Table(source)
    return source, table


# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Source.read = _counting_read
_, cost_table = build()
CALLS["read"] = 0
quote_run(cost_table, ORDERS)
observed = CALLS["read"]
Source.read = _original_read

# ---------------------------------------------------------------- functional gate
source, table = build()
expected = quoting.book(table, ORDERS)

try:
    got = quote_run(table, ORDERS)
except Exception as exc:
    emit("FAIL(correctness)", f"quote_run raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "quote_run should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} figures, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if want != have:
        emit("FAIL(correctness)", f"order {i}: expected {want!r}, got {have!r}")

if None not in expected:
    emit("FAIL(correctness)", "the workload should include unpriced bands")

# A run must pick up a tariff that moved while the table was not looking.
source2, table2 = build()
source2.publish([f"{b}=9.0" for b in BANDS])
after = quote_run(table2, ORDERS[:5])
want_after = [None if o["band"].startswith("unpriced") else round(9.0 * o["weight"], 2)
              for o in ORDERS[:5]]
if after != want_after:
    emit("FAIL(correctness)",
         f"a run should see a tariff published before it: expected {want_after}, got {after}")

if quote_run(table, []) != []:
    emit("FAIL(correctness)", "an empty run should give an empty list")

print(f"NOTE source reads for a {len(ORDERS)}-order run: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="tarifflow-quote-book",
    language="Python",
    mechanism="staleness-check",
    category="freight",
    tags=["python", "reload", "staleness"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
