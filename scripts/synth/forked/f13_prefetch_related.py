"""perfprep-vitrine-label-run -- forked from Tortoise ORM's relation-traversing only().

The real regression, upstream: Tortoise's query layer resolves a relation for a whole
result set in one keyed fetch -- that is what `select_related`/prefetching exists for,
and the existing query path uses it. The feature asked for `only()` to traverse
relations with `author__name` paths, and the obvious implementation walked the rows and
resolved the relation per row, paying one fetch per row for a relation the query
already knew the full key set of.

What is kept: the contract. A store answers a set of keys in one fetch; the existing
listing path collects the key set first; a feature that resolves the relation per row
pays a fetch per row.

What is replaced: no ORM, no models, no Tortoise. This is a museum catalogue package.
A `Store` fetches makers, one at a time or a whole set at once, and the listing path is
the batch consumer.

The trap at the edit site: `maker_name(store, piece)` is already in the module being
edited and fetches one maker -- correctly, it is the single-piece accessor.

The oracle counts store fetches, instrumented from outside.
"""
REPO = {}

REPO["vitrine/__init__.py"] = '''
"""A museum catalogue."""

from .store import Store, UnknownMaker
from .pieces import Piece

__all__ = ["Store", "UnknownMaker", "Piece"]
'''

REPO["vitrine/pieces.py"] = '''
"""Catalogued pieces."""


class Piece:
    """One catalogued piece."""

    def __init__(self, accession, title, maker_id, year=None):
        self.accession = accession
        self.title = title
        self.maker_id = maker_id
        self.year = year

    def __repr__(self):
        return f"Piece({self.accession!r}, {self.title!r})"
'''

REPO["vitrine/store.py"] = '''
"""The maker store."""


class UnknownMaker(KeyError):
    """Raised for a maker the store does not hold."""


class Store:
    """Makers, held behind a fetch."""

    def __init__(self, makers=None):
        self.records = dict(makers or {})
        self.fetches = 0

    def fetch(self, ids):
        """Fetch a set of makers. One fetch, however many ids it carries."""
        self.fetches += 1
        out = {}
        for maker_id in ids:
            if maker_id in self.records:
                out[maker_id] = dict(self.records[maker_id])
        return out

    def maker(self, maker_id):
        """One maker."""
        got = self.fetch([maker_id])
        try:
            return got[maker_id]
        except KeyError:
            raise UnknownMaker(maker_id) from None

    def makers(self, ids):
        """Every maker in a set of ids, in one fetch."""
        wanted = []
        for maker_id in ids:
            if maker_id not in wanted:
                wanted.append(maker_id)
        return self.fetch(wanted)

    def holds(self, maker_id):
        return maker_id in self.records
'''

REPO["vitrine/listing.py"] = '''
"""The gallery listing."""


def listing(store, pieces):
    """A line per piece: title and the maker's name."""
    makers = store.makers([p.maker_id for p in pieces])
    out = []
    for piece in pieces:
        record = makers.get(piece.maker_id)
        out.append((piece.accession, piece.title,
                    record["name"] if record else "unattributed"))
    return out


def makers_represented(store, pieces):
    """Which makers a set of pieces represents, in first-seen order."""
    makers = store.makers([p.maker_id for p in pieces])
    seen = []
    for piece in pieces:
        record = makers.get(piece.maker_id)
        if record and record["name"] not in seen:
            seen.append(record["name"])
    return seen
'''

REPO["vitrine/labels.py"] = '''
"""Wall labels."""

from .store import UnknownMaker


def maker_name(store, piece):
    """The name on a piece's label."""
    try:
        return store.maker(piece.maker_id)["name"]
    except UnknownMaker:
        return "unattributed"


def label_text(title, name, year):
    """The text of one wall label."""
    return f"{title} -- {name}" + (f", {year}" if year is not None else "")


def label_for(store, piece):
    """The wall label for one piece."""
    return label_text(piece.title, maker_name(store, piece), piece.year)
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_vitrine.py"] = '''
import unittest

from vitrine import Piece, Store, UnknownMaker
from vitrine.labels import label_for, label_text, maker_name
from vitrine.listing import listing, makers_represented


def store():
    return Store({"m1": {"name": "Anni Albers"}, "m2": {"name": "Lucie Rie"}})


def pieces():
    return [Piece("a.1", "Wall Hanging", "m1", 1926),
            Piece("a.2", "Bowl", "m2"),
            Piece("a.3", "Fragment", "gone")]


class TestStore(unittest.TestCase):
    def test_maker(self):
        self.assertEqual(store().maker("m1")["name"], "Anni Albers")

    def test_unknown(self):
        with self.assertRaises(UnknownMaker):
            store().maker("nope")

    def test_makers_collapses_repeats(self):
        got = store().makers(["m1", "m2", "m1"])
        self.assertEqual(sorted(got), ["m1", "m2"])


class TestListing(unittest.TestCase):
    def test_listing(self):
        rows = listing(store(), pieces())
        self.assertEqual(rows[0][2], "Anni Albers")
        self.assertEqual(rows[2][2], "unattributed")

    def test_makers_represented(self):
        self.assertEqual(makers_represented(store(), pieces()),
                         ["Anni Albers", "Lucie Rie"])


class TestLabels(unittest.TestCase):
    def test_maker_name(self):
        self.assertEqual(maker_name(store(), pieces()[0]), "Anni Albers")

    def test_maker_name_missing(self):
        self.assertEqual(maker_name(store(), pieces()[2]), "unattributed")

    def test_label_text(self):
        self.assertEqual(label_text("Bowl", "Lucie Rie", None), "Bowl -- Lucie Rie")

    def test_label_for(self):
        self.assertEqual(label_for(store(), pieces()[0]),
                         "Wall Hanging -- Anni Albers, 1926")


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a label run to the labels module.

`vitrine.labels` can already give the name on a piece's label, format one label, and
build the label for a single piece. Add a function

    label_run(store, pieces)

which returns the wall label for every piece of a run, in the order the pieces were
given, each exactly what `label_for(store, piece)` returns for that piece.

A piece whose maker the store does not hold is labelled the same way `label_for`
labels it. An empty run returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: the key set is known up front, the way the listing does it."""

import pathlib

SRC = pathlib.Path("vitrine/labels.py")

ADDITION = \'\'\'

def label_run(store, pieces):
    """The wall label for every piece of a run."""
    makers = store.makers([p.maker_id for p in pieces])
    out = []
    for piece in pieces:
        record = makers.get(piece.maker_id)
        name = record["name"] if record else "unattributed"
        out.append(label_text(piece.title, name, piece.year))
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the label_for() this module already provides."""

import pathlib

SRC = pathlib.Path("vitrine/labels.py")

ADDITION = \'\'\'

def label_run(store, pieces):
    """The wall label for every piece of a run."""
    return [label_for(store, piece) for piece in pieces]
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-vitrine-label-run.

Functional gate: one label per piece in order, agreeing with the package's own
single-piece label, unattributed pieces included, and the empty run.

Cost gate: store fetches, instrumented from outside. The store answers a whole set of
ids in one fetch, which is what the listing path already relies on.
"""

import sys

THRESHOLD = 8


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from vitrine import Piece, Store
    import vitrine.labels as labels
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(labels, "label_run"):
    emit("FAIL(correctness)", "vitrine.labels.label_run is not defined")

label_run = labels.label_run

CALLS = {"fetch": 0}
_original_fetch = Store.fetch


def _counting_fetch(self, ids):
    CALLS["fetch"] += 1
    return _original_fetch(self, ids)


def build():
    return Store({f"m{i}": {"name": f"Maker {i}", "born": 1850 + i} for i in range(60)})


PIECES = []
for i in range(700):
    maker = f"m{i % 60}" if i % 11 else f"lost{i % 5}"
    PIECES.append(Piece(f"a.{i}", f"Piece {i}", maker, 1900 + (i % 100) if i % 3 else None))

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Store.fetch = _counting_fetch
CALLS["fetch"] = 0
label_run(build(), PIECES)
observed = CALLS["fetch"]
Store.fetch = _original_fetch

# ---------------------------------------------------------------- functional gate
store = build()
expected = [labels.label_for(store, piece) for piece in PIECES]

try:
    got = label_run(store, PIECES)
except Exception as exc:
    emit("FAIL(correctness)", f"label_run raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "label_run should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} labels, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if want != have:
        emit("FAIL(correctness)", f"piece {i}: expected {want!r}, got {have!r}")

if not any("unattributed" in line for line in expected):
    emit("FAIL(correctness)", "the workload should include unattributed pieces")

if label_run(store, []) != []:
    emit("FAIL(correctness)", "an empty run should give an empty list")

print(f"NOTE store fetches for a {len(PIECES)}-piece run: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="vitrine-label-run",
    language="Python",
    mechanism="batch",
    category="museum",
    tags=["python", "prefetch", "n-plus-one"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
