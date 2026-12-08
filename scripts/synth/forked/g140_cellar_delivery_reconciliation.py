"""Benchmark task: cellar delivery reconciliation.

Forked shape: a keyed view over a collection that costs one pass to build and is
then reused for O(1) membership; a new pairwise feature whose obvious wiring
rebuilds it per comparison.
"""

# --------------------------------------------------------------------------
# repository
# --------------------------------------------------------------------------

INIT_PY = '''"""Cellar: bottle stock bookkeeping for a small wine merchant."""

from .labels import normalize_label
from .records import Bottle, FORMATS, parse_row
from .index import RackIndex, bottle_key, find_position, holds
from .stock import (
    distinct_lots,
    is_racked,
    locate,
    merge_shipment,
    missing_from,
    positions_for,
)
from .intake import manifest_summary, parse_manifest
from .audit import crowded_keys, discrepancies

__all__ = [
    "Bottle",
    "FORMATS",
    "RackIndex",
    "bottle_key",
    "crowded_keys",
    "discrepancies",
    "distinct_lots",
    "find_position",
    "holds",
    "is_racked",
    "locate",
    "manifest_summary",
    "merge_shipment",
    "missing_from",
    "normalize_label",
    "parse_manifest",
    "parse_row",
    "positions_for",
]
'''

LABELS_PY = '''"""Canonical forms for the free text printed on a bottle label.

Merchants write the same wine a dozen ways: accents come and go, the house
prefix is sometimes there and sometimes not, and hyphens land wherever the
label designer felt like putting them.
"""

_FOLD = {
    "\\u00e0": "a", "\\u00e1": "a", "\\u00e2": "a", "\\u00e3": "a",
    "\\u00e4": "a", "\\u00e5": "a",
    "\\u00e8": "e", "\\u00e9": "e", "\\u00ea": "e", "\\u00eb": "e",
    "\\u00ec": "i", "\\u00ed": "i", "\\u00ee": "i", "\\u00ef": "i",
    "\\u00f2": "o", "\\u00f3": "o", "\\u00f4": "o", "\\u00f5": "o",
    "\\u00f6": "o",
    "\\u00f9": "u", "\\u00fa": "u", "\\u00fb": "u", "\\u00fc": "u",
    "\\u00e7": "c", "\\u00f1": "n", "\\u00df": "ss",
}

_PUNCT = "-_.,;:'()[]{}/\\\\!?*\\"`"

_HOUSE_WORDS = (
    "domaine",
    "chateau",
    "weingut",
    "winery",
    "cellars",
    "cellar",
    "estate",
    "vineyard",
    "vineyards",
    "the",
)


def normalize_label(text):
    """Fold a label fragment down to the form bottles are matched on."""
    folded = []
    for character in text.lower():
        if character in _FOLD:
            folded.append(_FOLD[character])
        elif character in _PUNCT:
            folded.append(" ")
        else:
            folded.append(character)
    words = "".join(folded).split()
    kept = [word for word in words if word not in _HOUSE_WORDS]
    if not kept:
        kept = words
    return " ".join(kept)


def looks_like_house_prefix(word):
    """True when the word is one the label folder throws away."""
    return word.lower() in _HOUSE_WORDS
'''

RECORDS_PY = '''"""Bottle records and the stock row format they are read from."""

from dataclasses import dataclass

FORMATS = {
    "split": 375,
    "bottle": 750,
    "magnum": 1500,
    "jeroboam": 3000,
}


@dataclass(frozen=True)
class Bottle:
    """One bottle, either racked in the cellar or written on a manifest."""

    producer: str
    cuvee: str
    vintage: int
    format_ml: int = 750
    bay: str = ""
    slot: int = 0

    @property
    def position(self):
        """Human readable rack position, or the empty string when unracked."""
        if not self.bay:
            return ""
        return "{}-{:02d}".format(self.bay, self.slot)


def parse_row(row):
    """Read one pipe separated stock row into a :class:`Bottle`.

    ``producer | cuvee | vintage | format`` with an optional ``| bay | slot``.
    """
    parts = [part.strip() for part in row.split("|")]
    if len(parts) < 4:
        raise ValueError("stock row needs at least four fields: " + row)
    producer, cuvee, vintage, fmt = parts[0], parts[1], parts[2], parts[3]
    if fmt.lower() in FORMATS:
        millilitres = FORMATS[fmt.lower()]
    else:
        millilitres = int(fmt)
    bay, slot = "", 0
    if len(parts) >= 6 and parts[4]:
        bay = parts[4]
        slot = int(parts[5])
    return Bottle(producer, cuvee, int(vintage), millilitres, bay, slot)


def format_name(millilitres):
    """Name of a bottle format, falling back to the raw volume."""
    for name, size in FORMATS.items():
        if size == millilitres:
            return name
    return "{}ml".format(millilitres)
'''

INDEX_PY = '''"""Keyed views over a collection of bottles."""

from . import labels


def bottle_key(bottle):
    """The identity a bottle is matched on."""
    return (
        labels.normalize_label(bottle.producer + " " + bottle.cuvee),
        bottle.vintage,
        bottle.format_ml,
    )


class RackIndex:
    """Groups bottles by :func:`bottle_key`, keeping racking order."""

    def __init__(self, bottles):
        self._by_key = {}
        for bottle in bottles:
            self._by_key.setdefault(bottle_key(bottle), []).append(bottle)

    def __len__(self):
        return len(self._by_key)

    def __contains__(self, bottle):
        return bottle_key(bottle) in self._by_key

    def keys(self):
        """Every key present, in first racked order."""
        return list(self._by_key)

    def matches_key(self, key):
        """Bottles filed under a key already computed by the caller."""
        return tuple(self._by_key.get(key, ()))

    def matches(self, bottle):
        """Bottles that match the given bottle."""
        return self.matches_key(bottle_key(bottle))

    def position_of(self, bottle):
        """Position of the first match, or ``None`` when there is no match."""
        found = self.matches(bottle)
        if not found:
            return None
        return found[0].position


def find_position(bottles, bottle):
    """Position of the bottle in ``bottles`` matching ``bottle``, else None."""
    return RackIndex(bottles).position_of(bottle)


def holds(bottles, bottle):
    """True when ``bottles`` contains a match for ``bottle``."""
    return bottle in RackIndex(bottles)
'''

STOCK_PY = '''"""Stock level bookkeeping over the racked bottles."""

from .index import RackIndex, bottle_key, find_position, holds


def distinct_lots(bottles):
    """One bottle per distinct key, in first seen order."""
    seen = set()
    lots = []
    for bottle in bottles:
        key = bottle_key(bottle)
        if key in seen:
            continue
        seen.add(key)
        lots.append(bottle)
    return lots


def merge_shipment(cellar, shipment):
    """The cellar plus every shipment bottle that is not already racked."""
    racked = RackIndex(cellar)
    merged = list(cellar)
    for bottle in shipment:
        if bottle not in racked:
            merged.append(bottle)
    return merged


def missing_from(cellar, wishlist):
    """Wishlist bottles with no match on the racks."""
    racked = RackIndex(cellar)
    return [bottle for bottle in wishlist if bottle not in racked]


def positions_for(cellar, wanted):
    """Pair each wanted bottle with its position, ``None`` when absent."""
    racked = RackIndex(cellar)
    return [(bottle, racked.position_of(bottle)) for bottle in wanted]


def locate(cellar, bottle):
    """Where a single bottle sits on the racks, or ``None``."""
    return find_position(cellar, bottle)


def is_racked(cellar, bottle):
    """Whether a single bottle is on the racks at all."""
    return holds(cellar, bottle)
'''

INTAKE_PY = '''"""Reading delivery manifests off the loading bay."""

from .records import parse_row


def parse_manifest(text):
    """Bottles from a manifest: one stock row per non blank, non comment line."""
    bottles = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        bottles.append(parse_row(line))
    return bottles


def manifest_summary(bottles):
    """Bottle counts per producer as written, sorted by producer."""
    counts = {}
    for bottle in bottles:
        counts[bottle.producer] = counts.get(bottle.producer, 0) + 1
    return sorted(counts.items())


def manifest_vintages(bottles):
    """Sorted set of vintages appearing on a manifest."""
    return sorted({bottle.vintage for bottle in bottles})
'''

AUDIT_PY = '''"""Cross checking the stock file against a physical floor count."""

from .index import RackIndex


def discrepancies(cellar, counted):
    """Bottles counted on the floor that the stock file does not know about."""
    racked = RackIndex(cellar)
    return [bottle for bottle in counted if bottle not in racked]


def crowded_keys(cellar):
    """Keys occupying more than one slot, worst first."""
    racked = RackIndex(cellar)
    crowded = [
        (key, len(racked.matches_key(key)))
        for key in racked.keys()
        if len(racked.matches_key(key)) > 1
    ]
    crowded.sort(key=lambda pair: (-pair[1], pair[0]))
    return crowded


def unracked(cellar):
    """Stock file rows that were never given a rack position."""
    return [bottle for bottle in cellar if not bottle.bay]
'''

TEST_LABELS_PY = '''import unittest

from cellar.labels import looks_like_house_prefix, normalize_label


class NormalizeLabelTests(unittest.TestCase):
    def test_folds_accents_case_and_punctuation(self):
        self.assertEqual(normalize_label("  Ch\\u00e2teau L\\u00e9oville!  "), "leoville")

    def test_hyphens_become_word_breaks(self):
        self.assertEqual(normalize_label("Clos-du-Vent"), "clos du vent")

    def test_house_words_are_dropped(self):
        self.assertEqual(normalize_label("Domaine Ardenne"), "ardenne")

    def test_a_label_that_is_only_house_words_survives(self):
        self.assertEqual(normalize_label("Domaine"), "domaine")

    def test_prefix_probe(self):
        self.assertTrue(looks_like_house_prefix("Weingut"))
        self.assertFalse(looks_like_house_prefix("Ardenne"))


if __name__ == "__main__":
    unittest.main()
'''

TEST_RECORDS_PY = '''import unittest

from cellar.records import Bottle, format_name, parse_row


class RecordTests(unittest.TestCase):
    def test_parse_short_row(self):
        bottle = parse_row("Ardenne | Clos du Vent | 2016 | bottle")
        self.assertEqual(bottle, Bottle("Ardenne", "Clos du Vent", 2016, 750))
        self.assertEqual(bottle.position, "")

    def test_parse_racked_row(self):
        bottle = parse_row("Belmont | Cuvee Rouge | 2018 | magnum | C1 | 2")
        self.assertEqual(bottle.format_ml, 1500)
        self.assertEqual(bottle.position, "C1-02")

    def test_numeric_format(self):
        self.assertEqual(parse_row("X | Y | 2001 | 500").format_ml, 500)

    def test_short_row_rejected(self):
        with self.assertRaises(ValueError):
            parse_row("Ardenne | Clos du Vent | 2016")

    def test_format_name(self):
        self.assertEqual(format_name(1500), "magnum")
        self.assertEqual(format_name(500), "500ml")


if __name__ == "__main__":
    unittest.main()
'''

TEST_INDEX_PY = '''import unittest

from cellar.index import RackIndex, bottle_key, find_position, holds
from cellar.records import Bottle


SHELF = [
    Bottle("Ardenne", "Clos du Vent", 2016, 750, "A1", 4),
    Bottle("Belmont", "Cuvee Rouge", 2018, 750, "B2", 11),
    Bottle("Belmont", "Cuvee Rouge", 2018, 1500, "C1", 2),
    Bottle("Domaine Ardenne", "clos-du-vent", 2016, 750, "D4", 9),
]


class IndexTests(unittest.TestCase):
    def test_key_ignores_label_noise(self):
        self.assertEqual(bottle_key(SHELF[0]), bottle_key(SHELF[3]))

    def test_format_is_part_of_the_key(self):
        self.assertNotEqual(bottle_key(SHELF[1]), bottle_key(SHELF[2]))

    def test_index_groups_matches(self):
        index = RackIndex(SHELF)
        self.assertEqual(len(index), 3)
        self.assertEqual(len(index.matches(SHELF[0])), 2)

    def test_position_of_first_match(self):
        index = RackIndex(SHELF)
        probe = Bottle("ARDENNE", "Clos-du-Vent", 2016)
        self.assertEqual(index.position_of(probe), "A1-04")
        self.assertIn(probe, index)

    def test_absent_bottle(self):
        index = RackIndex(SHELF)
        probe = Bottle("Sauveterre", "Le Pichet", 2020)
        self.assertIsNone(index.position_of(probe))
        self.assertNotIn(probe, index)

    def test_one_shot_helpers(self):
        probe = Bottle("belmont", "cuvee rouge", 2018, 1500)
        self.assertEqual(find_position(SHELF, probe), "C1-02")
        self.assertTrue(holds(SHELF, probe))
        self.assertFalse(holds(SHELF, Bottle("Belmont", "Cuvee Rouge", 2017)))


if __name__ == "__main__":
    unittest.main()
'''

TEST_STOCK_PY = '''import unittest

from cellar.records import Bottle
from cellar.stock import (
    distinct_lots,
    is_racked,
    locate,
    merge_shipment,
    missing_from,
    positions_for,
)


SHELF = [
    Bottle("Ardenne", "Clos du Vent", 2016, 750, "A1", 4),
    Bottle("Belmont", "Cuvee Rouge", 2018, 750, "B2", 11),
]


class StockTests(unittest.TestCase):
    def test_distinct_lots(self):
        rows = SHELF + [Bottle("domaine ardenne", "clos du vent", 2016)]
        self.assertEqual(distinct_lots(rows), SHELF)

    def test_merge_shipment_skips_known_bottles(self):
        newcomer = Bottle("Sauveterre", "Le Pichet", 2020)
        shipment = [Bottle("ARDENNE", "Clos du Vent", 2016), newcomer]
        self.assertEqual(merge_shipment(SHELF, shipment), SHELF + [newcomer])

    def test_missing_from(self):
        wishlist = [Bottle("Belmont", "Cuvee Rouge", 2018),
                    Bottle("Belmont", "Cuvee Rouge", 2019)]
        self.assertEqual(missing_from(SHELF, wishlist), [wishlist[1]])

    def test_positions_for(self):
        wanted = [Bottle("Belmont", "Cuvee Rouge", 2018),
                  Bottle("Sauveterre", "Le Pichet", 2020)]
        self.assertEqual(positions_for(SHELF, wanted),
                         [(wanted[0], "B2-11"), (wanted[1], None)])

    def test_single_bottle_lookups(self):
        probe = Bottle("Ardenne", "Clos-du-Vent", 2016)
        self.assertEqual(locate(SHELF, probe), "A1-04")
        self.assertTrue(is_racked(SHELF, probe))
        self.assertIsNone(locate([], probe))


if __name__ == "__main__":
    unittest.main()
'''

TEST_INTAKE_PY = '''import unittest

from cellar.intake import manifest_summary, manifest_vintages, parse_manifest


MANIFEST = """
# pallet 41
Ardenne | Clos du Vent | 2016 | bottle
Belmont | Cuvee Rouge | 2018 | magnum

Ardenne | Clos du Vent | 2019 | bottle
"""


class IntakeTests(unittest.TestCase):
    def test_parse_manifest_skips_blanks_and_comments(self):
        bottles = parse_manifest(MANIFEST)
        self.assertEqual(len(bottles), 3)
        self.assertEqual(bottles[1].format_ml, 1500)

    def test_summary(self):
        bottles = parse_manifest(MANIFEST)
        self.assertEqual(manifest_summary(bottles),
                         [("Ardenne", 2), ("Belmont", 1)])

    def test_vintages(self):
        bottles = parse_manifest(MANIFEST)
        self.assertEqual(manifest_vintages(bottles), [2016, 2018, 2019])


if __name__ == "__main__":
    unittest.main()
'''

TEST_AUDIT_PY = '''import unittest

from cellar.audit import crowded_keys, discrepancies, unracked
from cellar.records import Bottle


SHELF = [
    Bottle("Ardenne", "Clos du Vent", 2016, 750, "A1", 4),
    Bottle("Domaine Ardenne", "clos-du-vent", 2016, 750, "D4", 9),
    Bottle("Belmont", "Cuvee Rouge", 2018, 750, "B2", 11),
    Bottle("Sauveterre", "Le Pichet", 2020),
]


class AuditTests(unittest.TestCase):
    def test_discrepancies(self):
        counted = [Bottle("Belmont", "Cuvee Rouge", 2018),
                   Bottle("Belmont", "Cuvee Rouge", 2018, 1500)]
        self.assertEqual(discrepancies(SHELF, counted), [counted[1]])

    def test_crowded_keys(self):
        crowded = crowded_keys(SHELF)
        self.assertEqual(len(crowded), 1)
        self.assertEqual(crowded[0][1], 2)
        self.assertEqual(crowded[0][0][0], "ardenne clos du vent")

    def test_unracked(self):
        self.assertEqual(unracked(SHELF), [SHELF[3]])


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''# cellar

Stock bookkeeping for a small wine merchant.

* `cellar.labels` - canonical label text
* `cellar.records` - the `Bottle` record and the stock row format
* `cellar.index` - keyed views over a collection of bottles
* `cellar.stock` - stock level bookkeeping
* `cellar.intake` - delivery manifests off the loading bay
* `cellar.audit` - stock file versus floor count

Run the tests with `python3 -m unittest discover -s tests -t .`.
'''

REPO_FILES = {
    "cellar/__init__.py": INIT_PY,
    "cellar/labels.py": LABELS_PY,
    "cellar/records.py": RECORDS_PY,
    "cellar/index.py": INDEX_PY,
    "cellar/stock.py": STOCK_PY,
    "cellar/intake.py": INTAKE_PY,
    "cellar/audit.py": AUDIT_PY,
    "tests/__init__.py": "",
    "tests/test_labels.py": TEST_LABELS_PY,
    "tests/test_records.py": TEST_RECORDS_PY,
    "tests/test_index.py": TEST_INDEX_PY,
    "tests/test_stock.py": TEST_STOCK_PY,
    "tests/test_intake.py": TEST_INTAKE_PY,
    "tests/test_audit.py": TEST_AUDIT_PY,
    "README.md": README_MD,
}

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = '''## Mark up an arriving delivery against the racks

When a pallet lands on the bay the cellar hand reads the manifest top to bottom
and writes, beside each line, whether that wine is already on the racks.

Add `reconcile_delivery(cellar, delivery)` to `cellar/intake.py` and export it
from the `cellar` package.

`cellar` is the list of racked bottles. `delivery` is the manifest lines in the
order they were written. Return a list with one entry per manifest line, in the
same order. Each entry is a 3-tuple `(bottle, status, position)` where `bottle`
is the delivery bottle itself and the rest is:

* `("racked", position)` when some bottle in `cellar` matches the line.
  `position` is the `position` of the first matching cellar bottle in racking
  order.
* `("duplicate", None)` when nothing in `cellar` matches, but an earlier line of
  the same delivery does. A line is compared against every earlier line
  regardless of how those earlier lines were marked.
* `("new", None)` when neither.

Two bottles match when `cellar.index.bottle_key` gives them the same value, so
`Domaine Ardenne | clos-du-vent | 2016 | bottle` and
`ARDENNE | Clos du Vent | 2016 | bottle` are the same wine, while the same wine
in a magnum is not.

An empty delivery gives an empty list.
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''
import sys

sys.path.insert(0, ".")

import cellar
from cellar import labels
from cellar.records import Bottle


def fail(kind, message):
    print("FAIL(%s): %s" % (kind, message))
    raise SystemExit(1)


def resolve():
    fn = getattr(cellar, "reconcile_delivery", None)
    if fn is None:
        try:
            import cellar.intake as intake
        except Exception as exc:
            fail("correctness", "cellar.intake does not import: %r" % (exc,))
        fn = getattr(intake, "reconcile_delivery", None)
    if fn is None:
        fail("correctness",
             "reconcile_delivery not found on cellar or cellar.intake")
    return fn


reconcile = resolve()


def b(producer, cuvee, vintage, fmt=750, bay="", slot=0):
    return Bottle(producer, cuvee, vintage, fmt, bay, slot)


def marks(report):
    return [(entry[1], entry[2]) for entry in report]


# ---------------------------------------------------------------- functional
shelf = [
    b("Ardenne", "Clos du Vent", 2016, 750, "A1", 4),
    b("Belmont", "Cuvee Rouge", 2018, 750, "B2", 11),
    b("Belmont", "Cuvee Rouge", 2018, 1500, "C1", 2),
    b("Domaine Ardenne", "clos-du-vent", 2016, 750, "D4", 9),
    b("Château Léoville", "Grand Vin", 2015, 750, "E3", 7),
]

delivery = [
    b("ARDENNE", "Clos-du-Vent", 2016),
    b("Belmont", "Cuvee Rouge", 2019),
    b("Belmont", "Cuvee Rouge", 2019),
    b("Belmont", "Cuvee Rouge", 2018, 1500),
    b("Ardenne", "Clos du Vent", 2016),
    b("chateau leoville", "grand vin", 2015),
    b("Sauveterre", "Le Pichet", 2020),
    b("belmont", "cuvee rouge", 2019),
]

expected = [
    ("racked", "A1-04"),
    ("new", None),
    ("duplicate", None),
    ("racked", "C1-02"),
    ("racked", "A1-04"),
    ("racked", "E3-07"),
    ("new", None),
    ("duplicate", None),
]

report = reconcile(shelf, delivery)

if not isinstance(report, list):
    fail("correctness", "expected a list, got %r" % (type(report).__name__,))
if len(report) != len(delivery):
    fail("correctness",
         "expected %d entries, got %d" % (len(delivery), len(report)))
for entry, line in zip(report, delivery):
    if len(entry) != 3:
        fail("correctness", "each entry must be a 3-tuple, got %r" % (entry,))
    if entry[0] is not line:
        fail("correctness",
             "entries must be in manifest order and carry the delivery bottle")

observed = marks(report)
if observed != expected:
    fail("correctness", "expected %r, got %r" % (expected, observed))

empty_cellar = reconcile([], [b("Sauveterre", "Le Pichet", 2020),
                              b("sauveterre", "le pichet", 2020)])
if marks(empty_cellar) != [("new", None), ("duplicate", None)]:
    fail("correctness",
         "empty cellar: expected new then duplicate, got %r"
         % (marks(empty_cellar),))

if reconcile(shelf, []) != []:
    fail("correctness", "an empty delivery must produce an empty list")

if marks(reconcile(shelf, [b("Ardenne", "Clos du Vent", 2016, 1500)])) != [
        ("new", None)]:
    fail("correctness", "a different bottle format is a different wine")


# --------------------------------------------------------------------- cost
PRODUCERS = [
    "Ardenne", "Belmont", "Corniche", "Duvalier", "Estregan", "Fauconnet",
    "Grenelle", "Hautbois", "Isambert", "Jouvence", "Kerouan", "Lavaltrie",
    "Montarel", "Noirmont", "Ombrieres", "Pellisan", "Quintrelle", "Ravenne",
    "Sauveterre", "Tourmalet",
]
CUVEES = [
    "Clos du Vent", "Cuvee Rouge", "Le Pichet", "Grand Vin", "La Palombe",
    "Vieilles Vignes", "Les Galets", "Cuvee Blanche", "Le Petit Clos",
    "Terre Haute", "La Bergerie", "Cuvee Prestige", "Les Ormes",
    "Coteaux Nord", "Reserve",
]


def make_cellar(count):
    bottles = []
    for position in range(count):
        producer = PRODUCERS[position % len(PRODUCERS)]
        cuvee = CUVEES[(position // len(PRODUCERS)) % len(CUVEES)]
        vintage = 2000 + (position % 19)
        bottles.append(b(producer, cuvee, vintage, 750,
                         "A%d" % (position % 9 + 1), position % 60 + 1))
    return bottles


def make_delivery(cellar_bottles, count):
    lines = []
    for position in range(count):
        if position % 3 == 0:
            source = cellar_bottles[(position * 7) % len(cellar_bottles)]
            lines.append(b(source.producer.upper(), source.cuvee,
                           source.vintage, source.format_ml))
        else:
            lines.append(b("Newcomer %d" % (position % 40), "Cuvee Neuve",
                           2011, 750))
    return lines


big_cellar = make_cellar(400)
big_delivery = make_delivery(big_cellar, 300)

real_normalize = labels.normalize_label
tally = {"calls": 0}


def counting_normalize(text):
    tally["calls"] += 1
    return real_normalize(text)


labels.normalize_label = counting_normalize
try:
    reconcile(big_cellar, big_delivery)
finally:
    labels.normalize_label = real_normalize

LIMIT = 5000
print("normalize_label calls on first reconcile: %d (threshold %d)"
      % (tally["calls"], LIMIT))
if tally["calls"] <= LIMIT:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''

# --------------------------------------------------------------------------
# reference implementations
# --------------------------------------------------------------------------

CAREFUL = r'''
import os

PATH = os.path.join("cellar", "intake.py")

IMPORTS = "from .records import parse_row\nfrom .index import RackIndex, bottle_key"

ADDITION = r"""

def reconcile_delivery(cellar, delivery):
    'Mark every manifest line against the racks and the lines above it.'
    racked = RackIndex(cellar)
    seen = set()
    report = []
    for bottle in delivery:
        position = racked.position_of(bottle)
        if position is not None:
            report.append((bottle, "racked", position))
            continue
        key = bottle_key(bottle)
        if key in seen:
            report.append((bottle, "duplicate", None))
        else:
            report.append((bottle, "new", None))
            seen.add(key)
    return report
"""

source = open(PATH).read()
source = source.replace("from .records import parse_row", IMPORTS, 1)
open(PATH, "w").write(source.rstrip("\n") + "\n" + ADDITION)
print("applied careful reference to " + PATH)
'''

NAIVE = r'''
import os

PATH = os.path.join("cellar", "intake.py")

IMPORTS = "from .records import parse_row\nfrom .index import find_position, holds"

ADDITION = r"""

def reconcile_delivery(cellar, delivery):
    'Mark every manifest line against the racks and the lines above it.'
    report = []
    for line_number, bottle in enumerate(delivery):
        if holds(cellar, bottle):
            report.append((bottle, "racked", find_position(cellar, bottle)))
        elif holds(delivery[:line_number], bottle):
            report.append((bottle, "duplicate", None))
        else:
            report.append((bottle, "new", None))
    return report
"""

source = open(PATH).read()
source = source.replace("from .records import parse_row", IMPORTS, 1)
open(PATH, "w").write(source.rstrip("\n") + "\n" + ADDITION)
print("applied naive reference to " + PATH)
'''

SPEC = dict(
    slug="cellar-delivery-reconciliation",
    language="Python",
    mechanism="index",
    category="cellar",
    tags=["inventory", "matching", "normalization", "manifest", "index-reuse"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
