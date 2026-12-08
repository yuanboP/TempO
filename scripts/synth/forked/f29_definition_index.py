"""perfprep-herbarium-locate-taxa -- forked from strawberry's locate-definition lookup.

The real regression, upstream: a strawberry schema keeps a name-to-definition map built
when the schema is created, and the existing lookup path reads it. The feature added a
CLI command that locates a definition by name, and the obvious implementation walked the
schema's definition list looking for a match -- a scan per name against a schema that
already answered the same question with a keyed read.

What is kept: the contract. The map is built when the collection is created and kept, an
existing path reads it, and a feature that scans the declaration sequence pays
definitions x names.

What is replaced: no GraphQL, no strawberry, no CLI. This is a herbarium package. A
`Flora` indexes its taxa when it is compiled; the determination path reads the index.

The trap at the edit site: `first_named(flora, name)` is already in the module being
edited and walks the accession order -- correctly, because `accessioned_before(flora,
name)` next to it can only be answered by walking.

The oracle counts accession-order steps, instrumented from outside.
"""
REPO = {}

REPO["herbarium/__init__.py"] = '''
"""A herbarium package."""

from .flora import Flora, Taxon, UnknownTaxon

__all__ = ["Flora", "Taxon", "UnknownTaxon"]
'''

REPO["herbarium/flora.py"] = '''
"""Floras and the taxa they carry."""


class UnknownTaxon(KeyError):
    """Raised for a name a flora does not carry."""


class Taxon:
    """One accessioned taxon."""

    def __init__(self, name, rank, sheet, collected=None):
        self.name = name
        self.rank = rank
        self.sheet = sheet
        self.collected = collected

    def __repr__(self):
        return f"Taxon({self.name!r}, {self.rank!r})"


class Flora:
    """Taxa in accession order, indexed by name when the flora is compiled."""

    def __init__(self, taxa):
        self.accessioned = list(taxa)
        self._by_name = {}
        for taxon in self.accessioned:
            self._by_name.setdefault(taxon.name, taxon)

    def order(self):
        """The taxa, in the order they were accessioned."""
        for taxon in self.accessioned:
            yield taxon

    def named(self, name):
        """The taxon carried under a name."""
        try:
            return self._by_name[name]
        except KeyError:
            raise UnknownTaxon(name) from None

    def carries(self, name):
        return name in self._by_name

    def names(self):
        return [t.name for t in self.accessioned]

    def __len__(self):
        return len(self.accessioned)
'''

REPO["herbarium/determination.py"] = '''
"""Determining specimens against a flora."""

from .flora import UnknownTaxon


def determine(flora, name):
    """The taxon a determination points at."""
    return flora.named(name)


def ranks(flora, names):
    """The rank of each named taxon the flora carries."""
    out = {}
    for name in names:
        if flora.carries(name) and name not in out:
            out[name] = flora.named(name).rank
    return out


def sheets(flora, names):
    """The sheet numbers behind a determination list, in the order given."""
    return [flora.named(n).sheet for n in names if flora.carries(n)]
'''

REPO["herbarium/locate.py"] = '''
"""Locating a taxon in the accession sequence."""

from .flora import UnknownTaxon


def first_named(flora, name):
    """The first taxon accessioned under a name, in accession order."""
    for taxon in flora.order():
        if taxon.name == name:
            return taxon
    raise UnknownTaxon(name)


def accessioned_before(flora, name):
    """The taxa accessioned before this one, in accession order."""
    out = []
    for taxon in flora.order():
        if taxon.name == name:
            return out
        out.append(taxon)
    raise UnknownTaxon(name)


def sheet_of(flora, name):
    """Which sheet a named taxon is mounted on."""
    return first_named(flora, name).sheet
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_herbarium.py"] = '''
import unittest

from herbarium import Flora, Taxon, UnknownTaxon
from herbarium.determination import determine, ranks, sheets
from herbarium.locate import accessioned_before, first_named, sheet_of


def flora():
    return Flora([Taxon("Rosa canina", "species", "H-1", 1887),
                  Taxon("Rosa", "genus", "H-2"),
                  Taxon("Quercus robur", "species", "H-3", 1901)])


class TestFlora(unittest.TestCase):
    def test_named(self):
        self.assertEqual(flora().named("Rosa").rank, "genus")

    def test_unknown(self):
        with self.assertRaises(UnknownTaxon):
            flora().named("Nope")

    def test_first_accession_wins(self):
        f = Flora([Taxon("A", "genus", "H-1"), Taxon("A", "species", "H-9")])
        self.assertEqual(f.named("A").sheet, "H-1")

    def test_names_and_len(self):
        self.assertEqual(flora().names()[1], "Rosa")
        self.assertEqual(len(flora()), 3)


class TestDetermination(unittest.TestCase):
    def test_determine(self):
        self.assertEqual(determine(flora(), "Rosa canina").sheet, "H-1")

    def test_ranks(self):
        self.assertEqual(ranks(flora(), ["Rosa", "Nope"]), {"Rosa": "genus"})

    def test_sheets(self):
        self.assertEqual(sheets(flora(), ["Quercus robur", "Nope"]), ["H-3"])


class TestLocate(unittest.TestCase):
    def test_first_named(self):
        self.assertEqual(first_named(flora(), "Rosa").sheet, "H-2")

    def test_first_named_unknown(self):
        with self.assertRaises(UnknownTaxon):
            first_named(flora(), "Nope")

    def test_accessioned_before(self):
        self.assertEqual([t.name for t in accessioned_before(flora(), "Rosa")],
                         ["Rosa canina"])

    def test_accessioned_before_unknown(self):
        with self.assertRaises(UnknownTaxon):
            accessioned_before(flora(), "Nope")

    def test_sheet_of(self):
        self.assertEqual(sheet_of(flora(), "Quercus robur"), "H-3")


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a bulk locator to the locate module.

`herbarium.locate` can already find the first taxon accessioned under a name, list what
was accessioned before it, and report its sheet. Add a function

    locate_taxa(flora, names)

which returns a dict mapping each name to the sheet the taxon carried under it is
mounted on.

A name the flora does not carry raises `UnknownTaxon`. A repeated name contributes one
entry. An empty name list returns an empty dict.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: the flora indexed its taxa when it was compiled."""

import pathlib

SRC = pathlib.Path("herbarium/locate.py")

ADDITION = \'\'\'

def locate_taxa(flora, names):
    """Which sheet each named taxon is mounted on."""
    out = {}
    for name in names:
        if name in out:
            continue
        out[name] = flora.named(name).sheet
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the sheet_of() this module already provides."""

import pathlib

SRC = pathlib.Path("herbarium/locate.py")

ADDITION = \'\'\'

def locate_taxa(flora, names):
    """Which sheet each named taxon is mounted on."""
    out = {}
    for name in names:
        if name in out:
            continue
        out[name] = sheet_of(flora, name)
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-herbarium-locate-taxa.

Functional gate: one entry per distinct name, sheets agreeing with the flora's own
index, repeats collapsed, an unknown name raising UnknownTaxon, and the empty list.

Cost gate: accession-order steps, instrumented from outside. A flora indexes its taxa
when it is compiled, which is what the determination path already reads.
"""

import sys

THRESHOLD = 3000


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from herbarium import Flora, Taxon, UnknownTaxon
    import herbarium.locate as locate
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(locate, "locate_taxa"):
    emit("FAIL(correctness)", "herbarium.locate.locate_taxa is not defined")

locate_taxa = locate.locate_taxa

CALLS = {"step": 0}
_original_order = Flora.order


def _counting_order(self):
    for taxon in _original_order(self):
        CALLS["step"] += 1
        yield taxon


GENERA = ["Rosa", "Quercus", "Carex", "Salix", "Poa", "Viola", "Rubus", "Acer"]


def build():
    taxa = []
    for i in range(1500):
        taxa.append(Taxon(f"{GENERA[i % len(GENERA)]} sp{i:04d}",
                          "species" if i % 3 else "genus",
                          f"H-{i:05d}", 1850 + i % 170))
    return Flora(taxa)


flora_names = build().names()
ASKED = [flora_names[(i * 311) % len(flora_names)] for i in range(700)]
ASKED += [ASKED[0], ASKED[0]]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Flora.order = _counting_order
CALLS["step"] = 0
locate_taxa(build(), ASKED)
observed = CALLS["step"]
Flora.order = _original_order

# ---------------------------------------------------------------- functional gate
flora = build()
expected = {}
for name in ASKED:
    if name not in expected:
        expected[name] = flora.named(name).sheet

try:
    got = locate_taxa(flora, ASKED)
except Exception as exc:
    emit("FAIL(correctness)", f"locate_taxa raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "locate_taxa should return a dict")
if set(got) != set(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} names, got {len(got)}")
for name, want in expected.items():
    if got[name] != want:
        emit("FAIL(correctness)", f"{name}: expected {want}, got {got[name]}")

if len(ASKED) == len(set(ASKED)):
    emit("FAIL(correctness)", "the workload should repeat a name")

if locate_taxa(flora, []) != {}:
    emit("FAIL(correctness)", "an empty name list should give an empty dict")

try:
    locate_taxa(flora, ["Never accessioned"])
except UnknownTaxon:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"an unknown name raised {exc!r}, expected UnknownTaxon")
else:
    emit("FAIL(correctness)", "an unknown name should raise UnknownTaxon")

print(f"NOTE accession-order steps for {len(set(ASKED))} names over "
      f"{len(flora)} taxa: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="herbarium-locate-taxa",
    language="Python",
    mechanism="index",
    category="natural-history",
    tags=["python", "definition-index", "lookup"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
