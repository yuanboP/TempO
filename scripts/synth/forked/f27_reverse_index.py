"""perfprep-ledgerbook-slice-folios -- forked from dask's reverse label slicing.

The real regression, upstream: a dask index keeps the label-to-position mapping it built
when the index was created, so slicing by label is a lookup; the existing slicing path
uses it. The feature added slicing by a reversed label order and the obvious
implementation searched the label sequence for each requested label, turning a lookup
into a scan repeated per label.

What is kept: the contract. Positions are worked out once, when the index is built, and
kept; an existing path reads them; a feature that searches the label sequence pays
labels x requests.

What is replaced: no arrays, no dask, no labelled axes. This is an accounting package.
A `Ledger` builds its folio-to-row map when it is opened, and the extract path reads it.

The trap at the edit site: `row_of(ledger, folio)` is already in the module being edited
and walks the folio order -- correctly, because `after(ledger, folio)` next to it can
only be answered by walking.

The oracle counts folio-order steps, instrumented from outside.
"""
REPO = {}

REPO["ledgerbook/__init__.py"] = '''
"""An accounting ledger package."""

from .ledger import Ledger, UnknownFolio

__all__ = ["Ledger", "UnknownFolio"]
'''

REPO["ledgerbook/ledger.py"] = '''
"""Ledgers."""


class UnknownFolio(KeyError):
    """Raised for a folio the ledger does not carry."""


class Ledger:
    """Rows, addressed by folio.

    Opening a ledger settles where each folio sits; that is what `at` reads.
    """

    def __init__(self, folios, rows):
        if len(folios) != len(rows):
            raise ValueError(f"{len(folios)} folios for {len(rows)} rows")
        self.folios = list(folios)
        self.rows = list(rows)
        self._at = {}
        for i, folio in enumerate(self.folios):
            self._at.setdefault(folio, i)

    def order(self):
        """The folios, in the order they were entered."""
        for folio in self.folios:
            yield folio

    def at(self, folio):
        """Where a folio sits."""
        try:
            return self._at[folio]
        except KeyError:
            raise UnknownFolio(folio) from None

    def carries(self, folio):
        return folio in self._at

    def row(self, folio):
        return self.rows[self.at(folio)]

    def __len__(self):
        return len(self.folios)
'''

REPO["ledgerbook/extract.py"] = '''
"""Pulling rows out of a ledger."""

from .ledger import UnknownFolio


def rows_for(ledger, folios):
    """The rows behind a set of folios, in the order asked for."""
    out = []
    for folio in folios:
        if ledger.carries(folio):
            out.append(ledger.row(folio))
    return out


def totals(ledger, folios):
    """What a set of folios adds up to."""
    return sum(row.get("amount", 0) for row in rows_for(ledger, folios))


def missing(ledger, folios):
    """Which of these folios the ledger does not carry, in the order given."""
    return [f for f in folios if not ledger.carries(f)]
'''

REPO["ledgerbook/slicing.py"] = '''
"""Slicing a ledger."""

from .ledger import UnknownFolio


def row_of(ledger, folio):
    """Where a folio sits, found by walking the entry order."""
    for i, entered in enumerate(ledger.order()):
        if entered == folio:
            return i
    raise UnknownFolio(folio)


def after(ledger, folio):
    """The folios entered after this one, in entry order."""
    out, seen = [], False
    for entered in ledger.order():
        if seen:
            out.append(entered)
        if entered == folio and not seen:
            seen = True
    if not seen:
        raise UnknownFolio(folio)
    return out


def span(ledger, first, last):
    """The folios from one to another inclusive, in entry order."""
    lo, hi = row_of(ledger, first), row_of(ledger, last)
    if lo > hi:
        lo, hi = hi, lo
    return ledger.folios[lo:hi + 1]
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_ledgerbook.py"] = '''
import unittest

from ledgerbook import Ledger, UnknownFolio
from ledgerbook.extract import missing, rows_for, totals
from ledgerbook.slicing import after, row_of, span


def ledger():
    return Ledger(["a", "b", "c", "d"],
                  [{"amount": 1}, {"amount": 2}, {"amount": 3}, {"amount": 4}])


class TestLedger(unittest.TestCase):
    def test_at(self):
        self.assertEqual(ledger().at("c"), 2)

    def test_unknown(self):
        with self.assertRaises(UnknownFolio):
            ledger().at("z")

    def test_row_and_len(self):
        self.assertEqual(ledger().row("b")["amount"], 2)
        self.assertEqual(len(ledger()), 4)

    def test_mismatched_lengths(self):
        with self.assertRaises(ValueError):
            Ledger(["a"], [])

    def test_first_entry_wins(self):
        self.assertEqual(Ledger(["a", "a"], [{"amount": 1}, {"amount": 9}]).at("a"), 0)


class TestExtract(unittest.TestCase):
    def test_rows_for(self):
        self.assertEqual([r["amount"] for r in rows_for(ledger(), ["c", "a"])], [3, 1])

    def test_rows_for_skips_absent(self):
        self.assertEqual(rows_for(ledger(), ["zz"]), [])

    def test_totals(self):
        self.assertEqual(totals(ledger(), ["a", "d"]), 5)

    def test_missing(self):
        self.assertEqual(missing(ledger(), ["a", "zz"]), ["zz"])


class TestSlicing(unittest.TestCase):
    def test_row_of(self):
        self.assertEqual(row_of(ledger(), "d"), 3)

    def test_row_of_unknown(self):
        with self.assertRaises(UnknownFolio):
            row_of(ledger(), "zz")

    def test_after(self):
        self.assertEqual(after(ledger(), "b"), ["c", "d"])

    def test_after_unknown(self):
        with self.assertRaises(UnknownFolio):
            after(ledger(), "zz")

    def test_span(self):
        self.assertEqual(span(ledger(), "b", "d"), ["b", "c", "d"])
        self.assertEqual(span(ledger(), "d", "b"), ["b", "c", "d"])


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a folio slice to the slicing module.

`ledgerbook.slicing` can already say where a folio sits, list the folios entered after
one, and take a span between two. Add a function

    slice_folios(ledger, folios)

which returns, for each folio asked for and in the order asked, the position it sits at
in the ledger.

A folio the ledger does not carry raises `UnknownFolio`. A repeated folio contributes a
position each time it is asked for. An empty folio list returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: the ledger settled the positions when it was opened."""

import pathlib

SRC = pathlib.Path("ledgerbook/slicing.py")

ADDITION = \'\'\'

def slice_folios(ledger, folios):
    """Where each of these folios sits."""
    out = []
    for folio in folios:
        out.append(ledger.at(folio))
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the row_of() this module already provides."""

import pathlib

SRC = pathlib.Path("ledgerbook/slicing.py")

ADDITION = \'\'\'

def slice_folios(ledger, folios):
    """Where each of these folios sits."""
    return [row_of(ledger, folio) for folio in folios]
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-ledgerbook-slice-folios.

Functional gate: one position per folio asked for, in order, agreeing with the ledger's
own address; repeats answered each time; an unknown folio raising UnknownFolio; the
empty list.

Cost gate: folio-order steps, instrumented from outside. Opening a ledger settles where
each folio sits, which is what the extract path already reads.
"""

import sys

THRESHOLD = 500


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from ledgerbook import Ledger, UnknownFolio
    import ledgerbook.slicing as slicing
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(slicing, "slice_folios"):
    emit("FAIL(correctness)", "ledgerbook.slicing.slice_folios is not defined")

slice_folios = slicing.slice_folios

CALLS = {"step": 0}
_original_order = Ledger.order


def _counting_order(self):
    for folio in _original_order(self):
        CALLS["step"] += 1
        yield folio


def build():
    folios = [f"f{i:05d}" for i in range(3000)]
    rows = [{"amount": (i * 7) % 977} for i in range(3000)]
    return Ledger(folios, rows)


ASKED = [f"f{(i * 173) % 3000:05d}" for i in range(600)] + ["f00042", "f00042"]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Ledger.order = _counting_order
CALLS["step"] = 0
slice_folios(build(), ASKED)
observed = CALLS["step"]
Ledger.order = _original_order

# ---------------------------------------------------------------- functional gate
ledger = build()
expected = [ledger.at(folio) for folio in ASKED]

try:
    got = slice_folios(ledger, ASKED)
except Exception as exc:
    emit("FAIL(correctness)", f"slice_folios raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "slice_folios should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} positions, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if want != have:
        emit("FAIL(correctness)", f"folio {ASKED[i]}: expected {want}, got {have}")

if len(ASKED) == len(set(ASKED)):
    emit("FAIL(correctness)", "the workload should repeat a folio")

if slice_folios(ledger, []) != []:
    emit("FAIL(correctness)", "an empty folio list should give an empty list")

try:
    slice_folios(ledger, ["never-entered"])
except UnknownFolio:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"an unknown folio raised {exc!r}, expected UnknownFolio")
else:
    emit("FAIL(correctness)", "an unknown folio should raise UnknownFolio")

print(f"NOTE folio-order steps for {len(ASKED)} folios over a {len(ledger)}-row ledger: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="ledgerbook-slice-folios",
    language="Python",
    mechanism="index",
    category="accounting",
    tags=["python", "reverse-index", "slicing"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
