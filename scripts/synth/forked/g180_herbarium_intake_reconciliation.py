"""Benchmark task: herbarium intake reconciliation.

Forked contract: a per-record canonicalisation cost that the repository already
pays exactly once per record through a batch container, a set of existing bulk
consumers that all reach that container, and a new feature whose obvious
implementation reaches the pairwise convenience helper instead.
"""

# --------------------------------------------------------------------------
# repository files
# --------------------------------------------------------------------------

INIT_PY = '''"""A small herbarium sheet catalogue."""

from .model import Sheet
from .keys import KeyTable, profile_key, same_profile

__all__ = ["Sheet", "KeyTable", "profile_key", "same_profile"]
'''

MODEL_PY = '''"""The one record type the herbarium stores."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Sheet:
    """A single mounted herbarium sheet."""

    accession: str
    taxon: str
    traits: tuple = ()
    collector: str = ""
    locality: str = ""
    year: int = 0

    def relabelled(self, taxon):
        """Return a copy of this sheet filed under a different taxon."""
        return replace(self, taxon=taxon)

    def with_traits(self, traits):
        """Return a copy of this sheet carrying a different trait list."""
        return replace(self, traits=tuple(traits))


def sort_by_accession(sheets):
    """Sheets ordered by accession number."""
    return sorted(sheets, key=lambda sheet: sheet.accession)
'''

TRAITS_PY = '''"""Trait vocabulary handling.

Curators write traits in whatever words their institution uses.  Everything in
this module turns those words into the vocabulary the herbarium files under.
"""

SYNONYMS = {
    "pubescent": "hairy",
    "villous": "hairy",
    "tomentose": "hairy",
    "downy": "hairy",
    "glabrous": "smooth",
    "glabrate": "smooth",
    "caespitose": "tufted",
    "cespitose": "tufted",
    "glaucescent": "glaucous",
    "pendulous": "pendent",
    "weeping": "pendulous",
    "coriaceous": "leathery",
    "chartaceous": "papery",
}

IMPLIED = {
    "hairy": ("indumentum",),
    "leathery": ("thickened",),
    "pendent": ("drooping",),
}

_KEEP = set("abcdefghijklmnopqrstuvwxyz-")


def normalise_token(token):
    """One trait word reduced to its filing form."""
    lowered = str(token).strip().lower()
    cleaned = "".join(ch for ch in lowered if ch in _KEEP or ch == " ")
    parts = [part for part in cleaned.replace("-", " ").split() if part]
    return " ".join(parts)


def resolve(token):
    """Follow the synonym chain for a single normalised trait word."""
    current = normalise_token(token)
    seen = set()
    while current in SYNONYMS and current not in seen:
        seen.add(current)
        current = SYNONYMS[current]
    return current


def expand(tokens):
    """Every trait word a sheet files under, including implied ones."""
    out = []
    for token in tokens:
        resolved = resolve(token)
        if not resolved:
            continue
        out.append(resolved)
        for extra in IMPLIED.get(resolved, ()):
            extra_resolved = resolve(extra)
            if extra_resolved:
                out.append(extra_resolved)
    return out


def normalise_taxon(name):
    """A taxon name reduced to its filing form."""
    lowered = str(name).strip().lower()
    parts = [part.strip(".,;") for part in lowered.split()]
    return " ".join(part for part in parts if part)
'''

KEYS_PY = '''"""Profile keys.

A sheet's profile is its taxon plus the trait vocabulary it expands to.  Two
sheets describing the same plant in different curatorial dialects share a
profile.
"""

from . import traits


def profile_key(sheet):
    """The filing key for a single sheet."""
    taxon = traits.normalise_taxon(sheet.taxon)
    tokens = sorted(set(traits.expand(sheet.traits)))
    return taxon + "::" + "|".join(tokens)


def same_profile(left, right):
    """True when two sheets file under the same profile."""
    return profile_key(left) == profile_key(right)


class KeyTable:
    """Profile keys for a batch of sheets."""

    def __init__(self, sheets=()):
        self._keys = {}
        for sheet in sheets:
            if sheet not in self._keys:
                self._keys[sheet] = profile_key(sheet)

    def __len__(self):
        return len(self._keys)

    def __contains__(self, sheet):
        return sheet in self._keys

    def key_for(self, sheet):
        """The profile key of one sheet."""
        try:
            return self._keys[sheet]
        except KeyError:
            key = self._keys[sheet] = profile_key(sheet)
            return key

    def entries(self):
        """(sheet, key) pairs in the order the sheets were handed over."""
        return list(self._keys.items())

    def distinct(self):
        """The set of profile keys present."""
        return set(self._keys.values())
'''

CATALOGUE_PY = '''"""The shelved collection."""

from .keys import KeyTable
from .model import sort_by_accession


class Catalogue:
    """Sheets currently on the shelves."""

    def __init__(self, sheets=()):
        self._sheets = list(sheets)

    def __len__(self):
        return len(self._sheets)

    def __iter__(self):
        return iter(self._sheets)

    def add(self, sheet):
        self._sheets.append(sheet)
        return sheet

    def extend(self, sheets):
        for sheet in sheets:
            self.add(sheet)

    def sheets(self):
        return list(self._sheets)

    def accessions(self):
        return [sheet.accession for sheet in self._sheets]

    def shelf_order(self):
        return sort_by_accession(self._sheets)


def dedupe_sheets(sheets):
    """The first sheet of each profile, in the order given."""
    sheets = list(sheets)
    table = KeyTable(sheets)
    seen = set()
    out = []
    for sheet in sheets:
        key = table.key_for(sheet)
        if key in seen:
            continue
        seen.add(key)
        out.append(sheet)
    return out


def group_by_profile(sheets):
    """Sheets bucketed by profile key."""
    sheets = list(sheets)
    table = KeyTable(sheets)
    groups = {}
    for sheet in sheets:
        groups.setdefault(table.key_for(sheet), []).append(sheet)
    return groups


def profile_counts(sheets):
    """How many sheets sit under each profile key."""
    return {key: len(group) for key, group in group_by_profile(sheets).items()}
'''

REVIEW_PY = '''"""Curatorial review helpers."""

from .catalogue import group_by_profile
from .keys import KeyTable, same_profile


def check_pair(left, right):
    """Whether a curator flagged pair really is one plant filed twice."""
    return same_profile(left, right)


def duplicate_clusters(sheets):
    """Groups of two or more sheets sharing a profile."""
    return [group for group in group_by_profile(sheets).values() if len(group) > 1]


def taxon_disagreements(sheets):
    """Profiles that somehow carry more than one written taxon spelling."""
    sheets = list(sheets)
    table = KeyTable(sheets)
    spellings = {}
    for sheet in sheets:
        spellings.setdefault(table.key_for(sheet), set()).add(sheet.taxon)
    return {key: sorted(names) for key, names in spellings.items() if len(names) > 1}


def orphan_profiles(sheets):
    """Profiles represented by exactly one sheet."""
    sheets = list(sheets)
    table = KeyTable(sheets)
    counts = {}
    for sheet in sheets:
        key = table.key_for(sheet)
        counts[key] = counts.get(key, 0) + 1
    return sorted(key for key, count in counts.items() if count == 1)
'''

INTAKE_PY = '''"""Handling of batches arriving from partner institutions."""

from .catalogue import dedupe_sheets
from .keys import KeyTable


def normalise_batch(sheets):
    """Arriving sheets with their accessions tidied up."""
    from dataclasses import replace

    out = []
    for sheet in sheets:
        accession = str(sheet.accession).strip().upper()
        out.append(sheet if accession == sheet.accession else replace(sheet, accession=accession))
    return out


def summarise_batch(sheets):
    """A short description of what a batch contains."""
    sheets = list(sheets)
    table = KeyTable(sheets)
    return {
        "sheets": len(sheets),
        "profiles": len(table.distinct()),
        "collectors": len({sheet.collector for sheet in sheets if sheet.collector}),
    }


def collapse_batch(sheets):
    """A batch with its own internal repeats dropped."""
    return dedupe_sheets(normalise_batch(sheets))


def shelve(catalogue, sheets):
    """Put a batch on the shelves and hand back what was shelved."""
    shelved = collapse_batch(sheets)
    catalogue.extend(shelved)
    return shelved
'''

TEST_KEYS_PY = '''import unittest

from herbarium import traits
from herbarium.keys import KeyTable, profile_key, same_profile
from herbarium.model import Sheet


def sheet(accession, taxon, tr=()):
    return Sheet(accession=accession, taxon=taxon, traits=tuple(tr))


class TraitTests(unittest.TestCase):
    def test_synonyms_collapse(self):
        self.assertEqual(traits.resolve("Pubescent"), "hairy")
        self.assertEqual(traits.resolve("GLABROUS"), "smooth")

    def test_expansion_adds_implied(self):
        self.assertEqual(traits.expand(["villous"]), ["hairy", "indumentum"])

    def test_taxon_normalisation(self):
        self.assertEqual(traits.normalise_taxon("  Carex   Nigra "), "carex nigra")


class KeyTests(unittest.TestCase):
    def test_dialects_share_a_key(self):
        left = sheet("A1", "Carex nigra", ["pubescent", "caespitose"])
        right = sheet("A2", "carex   NIGRA", ["Tufted", "villous"])
        self.assertEqual(profile_key(left), profile_key(right))
        self.assertTrue(same_profile(left, right))

    def test_different_taxa_differ(self):
        left = sheet("A1", "Carex nigra", ["tufted"])
        right = sheet("A2", "Salix alba", ["tufted"])
        self.assertFalse(same_profile(left, right))

    def test_table_answers_for_its_batch(self):
        sheets = [sheet("A1", "Carex nigra", ["tufted"]), sheet("A2", "Salix alba", [])]
        table = KeyTable(sheets)
        self.assertEqual(len(table), 2)
        self.assertEqual(table.key_for(sheets[0]), profile_key(sheets[0]))
        self.assertEqual(len(table.distinct()), 2)

    def test_table_answers_for_strangers(self):
        table = KeyTable([])
        stranger = sheet("Z9", "Betula pendula", ["weeping"])
        self.assertEqual(table.key_for(stranger), profile_key(stranger))
        self.assertIn(stranger, table)


if __name__ == "__main__":
    unittest.main()
'''

TEST_CATALOGUE_PY = '''import unittest

from herbarium.catalogue import (
    Catalogue,
    dedupe_sheets,
    group_by_profile,
    profile_counts,
)
from herbarium.model import Sheet


def sheet(accession, taxon, tr=()):
    return Sheet(accession=accession, taxon=taxon, traits=tuple(tr))


class CatalogueTests(unittest.TestCase):
    def setUp(self):
        self.sheets = [
            sheet("A3", "Carex nigra", ["tufted"]),
            sheet("A1", "carex NIGRA", ["caespitose"]),
            sheet("A2", "Salix alba", ["downy"]),
        ]

    def test_shelf_order(self):
        cat = Catalogue(self.sheets)
        self.assertEqual([s.accession for s in cat.shelf_order()], ["A1", "A2", "A3"])
        self.assertEqual(len(cat), 3)

    def test_add_and_iterate(self):
        cat = Catalogue()
        cat.add(self.sheets[0])
        cat.extend(self.sheets[1:])
        self.assertEqual(cat.accessions(), ["A3", "A1", "A2"])
        self.assertEqual(list(cat), self.sheets)

    def test_dedupe_keeps_first(self):
        kept = dedupe_sheets(self.sheets)
        self.assertEqual([s.accession for s in kept], ["A3", "A2"])

    def test_grouping(self):
        groups = group_by_profile(self.sheets)
        self.assertEqual(len(groups), 2)
        self.assertEqual(sorted(profile_counts(self.sheets).values()), [1, 2])


if __name__ == "__main__":
    unittest.main()
'''

TEST_REVIEW_PY = '''import unittest

from herbarium.model import Sheet
from herbarium.review import (
    check_pair,
    duplicate_clusters,
    orphan_profiles,
    taxon_disagreements,
)


def sheet(accession, taxon, tr=()):
    return Sheet(accession=accession, taxon=taxon, traits=tuple(tr))


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.sheets = [
            sheet("A1", "Carex nigra", ["tufted"]),
            sheet("A2", "Carex Nigra", ["caespitose"]),
            sheet("A3", "Salix alba", ["glabrous"]),
        ]

    def test_check_pair(self):
        self.assertTrue(check_pair(self.sheets[0], self.sheets[1]))
        self.assertFalse(check_pair(self.sheets[0], self.sheets[2]))

    def test_clusters(self):
        clusters = duplicate_clusters(self.sheets)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(len(clusters[0]), 2)

    def test_disagreements(self):
        found = taxon_disagreements(self.sheets)
        self.assertEqual(list(found.values()), [["Carex Nigra", "Carex nigra"]])

    def test_orphans(self):
        self.assertEqual(len(orphan_profiles(self.sheets)), 1)


if __name__ == "__main__":
    unittest.main()
'''

TEST_INTAKE_PY = '''import unittest

from herbarium.catalogue import Catalogue
from herbarium.intake import collapse_batch, normalise_batch, shelve, summarise_batch
from herbarium.model import Sheet


def sheet(accession, taxon, tr=(), collector=""):
    return Sheet(accession=accession, taxon=taxon, traits=tuple(tr), collector=collector)


class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.batch = [
            sheet(" b1 ", "Carex nigra", ["tufted"], "Hale"),
            sheet("b2", "carex nigra", ["caespitose"], "Hale"),
            sheet("B3", "Betula pendula", ["weeping"], "Okonjo"),
        ]

    def test_normalise(self):
        self.assertEqual([s.accession for s in normalise_batch(self.batch)], ["B1", "B2", "B3"])

    def test_summary(self):
        summary = summarise_batch(self.batch)
        self.assertEqual(summary["sheets"], 3)
        self.assertEqual(summary["profiles"], 2)
        self.assertEqual(summary["collectors"], 2)

    def test_collapse(self):
        collapsed = collapse_batch(self.batch)
        self.assertEqual([s.accession for s in collapsed], ["B1", "B3"])

    def test_shelve(self):
        cat = Catalogue()
        shelved = shelve(cat, self.batch)
        self.assertEqual(len(shelved), 2)
        self.assertEqual(cat.accessions(), ["B1", "B3"])


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''# herbarium

A small catalogue for mounted herbarium sheets.

- `herbarium/model.py` -- the `Sheet` record.
- `herbarium/traits.py` -- the trait vocabulary and the taxon filing form.
- `herbarium/keys.py` -- profile keys and `KeyTable`.
- `herbarium/catalogue.py` -- the shelved collection.
- `herbarium/review.py` -- curatorial review helpers.
- `herbarium/intake.py` -- batches arriving from partner institutions.

Run the tests with `python3 -m unittest discover -s tests -t .`.
'''

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = '''## Intake reconciliation

Sheets arrive from partner institutions in batches. Before any of them go on a
shelf a curator needs to know which ones the herbarium already holds.

Add two things to `herbarium/intake.py`:

- `ReconcileReport`, with two attributes:
  - `duplicates` -- a list of `(sheet, accession)` pairs
  - `accepted` -- a list of sheets
- `reconcile(shelved, arriving)`, taking two sequences of `Sheet` and returning a
  `ReconcileReport`.

For every sheet in `arriving`, in the order given:

- if some sheet in `shelved` has the same profile, append `(sheet, accession)` to
  `duplicates`, where `accession` is the accession of the earliest such sheet in
  `shelved` order;
- otherwise append the sheet to `accepted`.

Profile sameness is the notion `herbarium.keys.same_profile` already describes:
taxon and expanded traits, ignoring case, punctuation, whitespace and the order
traits were written in.

Arriving sheets are compared only against `shelved`. Two arriving sheets that
share a profile with each other, and with nothing shelved, are both accepted.
Neither input sequence is modified, and `reconcile` works on empty inputs.
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = '''"""Grading script for the intake reconciliation feature.

Run with python3 from the repository root.
"""

import sys

sys.path.insert(0, ".")

import herbarium.intake as intake
import herbarium.traits as traits
from herbarium.model import Sheet


def bail(kind, message):
    print("oracle: " + message)
    print("FAIL(" + kind + ")")
    raise SystemExit(1)


def sheet(accession, taxon, tr=()):
    return Sheet(accession=accession, taxon=taxon, traits=tuple(tr))


# ---------------------------------------------------------------- functional

reconcile = getattr(intake, "reconcile", None)
if not callable(reconcile):
    bail("correctness", "herbarium.intake.reconcile is missing")

shelved = [
    sheet("A1", "Carex nigra", ["glaucous", "caespitose"]),
    sheet("A2", "Salix alba", ["downy"]),
    sheet("A3", "carex  NIGRA", ["Tufted", "glaucescent"]),
]
arriving = [
    sheet("B1", "CAREX nigra", ["tufted", "glaucous"]),
    sheet("B2", "Betula pendula", ["weeping"]),
    sheet("B3", "betula   PENDULA", ["pendulous"]),
    sheet("B4", "Salix alba", ["pubescent"]),
]

shelved_copy = list(shelved)
arriving_copy = list(arriving)

report = reconcile(shelved, arriving)

if not hasattr(report, "duplicates") or not hasattr(report, "accepted"):
    bail("correctness", "reconcile did not return an object with .duplicates and .accepted")

duplicates = list(report.duplicates)
accepted = list(report.accepted)

if [s.accession for s, _ in duplicates] != ["B1", "B4"]:
    bail("correctness", "wrong duplicate sheets: %r" % ([s.accession for s, _ in duplicates],))
if [a for _, a in duplicates] != ["A1", "A2"]:
    bail("correctness", "wrong matched accessions: %r" % ([a for _, a in duplicates],))
if [s.accession for s in accepted] != ["B2", "B3"]:
    bail("correctness", "wrong accepted sheets: %r" % ([s.accession for s in accepted],))
if shelved != shelved_copy or arriving != arriving_copy:
    bail("correctness", "reconcile modified one of its inputs")

empty = reconcile([], [])
if list(empty.duplicates) or list(empty.accepted):
    bail("correctness", "reconcile([], []) should report nothing")
only_new = reconcile([], arriving)
if [s.accession for s in only_new.accepted] != ["B1", "B2", "B3", "B4"]:
    bail("correctness", "with nothing shelved every arriving sheet is accepted")
if list(only_new.duplicates):
    bail("correctness", "with nothing shelved nothing is a duplicate")
nothing_arriving = reconcile(shelved, [])
if list(nothing_arriving.accepted) or list(nothing_arriving.duplicates):
    bail("correctness", "an empty arriving batch reports nothing")

# ------------------------------------------------------------------ workload


def batch(prefix, count, offset):
    out = []
    for i in range(count):
        index = i + offset
        out.append(
            sheet(
                "%s%04d" % (prefix, i),
                "Genus%03d species%04d" % (index % 89, index),
                (
                    "trait%03d" % (index % 17),
                    "trait%03d" % (index % 31),
                    "hairy" if index % 2 else "glabrous",
                ),
            )
        )
    return out


SHELF_SIZE = 300
BATCH_SIZE = 300

big_shelved = batch("H", SHELF_SIZE, 0)
big_arriving = batch("N", BATCH_SIZE, 100000)
for slot, source in ((11, 7), (150, 220), (287, 41)):
    big_arriving[slot] = big_shelved[source].with_traits(
        tuple(reversed(big_shelved[source].traits))
    )

expansions = [0]
original_expand = traits.expand


def counted_expand(tokens):
    expansions[0] += 1
    return original_expand(tokens)


traits.expand = counted_expand
try:
    big_report = reconcile(big_shelved, big_arriving)
finally:
    traits.expand = original_expand

observed = expansions[0]
limit = 4 * (SHELF_SIZE + BATCH_SIZE)

if len(list(big_report.duplicates)) != 3 or len(list(big_report.accepted)) != BATCH_SIZE - 3:
    bail(
        "correctness",
        "workload reconciled wrongly: %d duplicates, %d accepted"
        % (len(list(big_report.duplicates)), len(list(big_report.accepted))),
    )

print("trait expansions on first reconcile: %d (limit %d)" % (observed, limit))

if observed <= limit:
    print("PASS(efficient)")
    raise SystemExit(0)

print("FAIL(regressed)")
raise SystemExit(1)
'''

# --------------------------------------------------------------------------
# reference implementations (self-applying scripts)
# --------------------------------------------------------------------------

CAREFUL = '''"""Apply the efficient reference implementation."""

import io
import os

PATH = os.path.join("herbarium", "intake.py")

ADDITION = \'\'\'

class ReconcileReport:
    """What a curator learns about an arriving batch."""

    def __init__(self, duplicates=None, accepted=None):
        self.duplicates = list(duplicates or [])
        self.accepted = list(accepted or [])

    def __repr__(self):
        return "ReconcileReport(duplicates=%r, accepted=%r)" % (self.duplicates, self.accepted)


def reconcile(shelved, arriving):
    """Split an arriving batch into what is already held and what is not."""
    shelved = list(shelved)
    arriving = list(arriving)
    table = KeyTable(shelved + arriving)

    held = {}
    for sheet in shelved:
        key = table.key_for(sheet)
        if key not in held:
            held[key] = sheet.accession

    report = ReconcileReport()
    for sheet in arriving:
        matched = held.get(table.key_for(sheet))
        if matched is None:
            report.accepted.append(sheet)
        else:
            report.duplicates.append((sheet, matched))
    return report
\'\'\'

with io.open(PATH, "r", encoding="utf-8") as handle:
    source = handle.read()

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\\n") + "\\n" + ADDITION)

print("applied careful reference to " + PATH)
'''

NAIVE = '''"""Apply the correct-but-costly reference implementation."""

import io
import os

PATH = os.path.join("herbarium", "intake.py")

ADDITION = \'\'\'

class ReconcileReport:
    """What a curator learns about an arriving batch."""

    def __init__(self, duplicates=None, accepted=None):
        self.duplicates = list(duplicates or [])
        self.accepted = list(accepted or [])

    def __repr__(self):
        return "ReconcileReport(duplicates=%r, accepted=%r)" % (self.duplicates, self.accepted)


def reconcile(shelved, arriving):
    """Split an arriving batch into what is already held and what is not."""
    shelved = list(shelved)
    arriving = list(arriving)

    report = ReconcileReport()
    for sheet in arriving:
        matched = None
        for existing in shelved:
            if same_profile(sheet, existing):
                matched = existing.accession
                break
        if matched is None:
            report.accepted.append(sheet)
        else:
            report.duplicates.append((sheet, matched))
    return report
\'\'\'

with io.open(PATH, "r", encoding="utf-8") as handle:
    source = handle.read()

if "same_profile" not in source:
    source = source.replace(
        "from .keys import KeyTable",
        "from .keys import KeyTable, same_profile",
        1,
    )

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\\n") + "\\n" + ADDITION)

print("applied naive reference to " + PATH)
'''

# --------------------------------------------------------------------------

SPEC = dict(
    slug="herbarium-intake-reconciliation",
    language="Python",
    mechanism="batch",
    category="herbarium",
    tags=[
        "python",
        "batch",
        "profile-key",
        "deduplication",
        "catalogue",
        "quadratic-regression",
    ],
    instruction=INSTRUCTION,
    repo_files={
        "herbarium/__init__.py": INIT_PY,
        "herbarium/model.py": MODEL_PY,
        "herbarium/traits.py": TRAITS_PY,
        "herbarium/keys.py": KEYS_PY,
        "herbarium/catalogue.py": CATALOGUE_PY,
        "herbarium/review.py": REVIEW_PY,
        "herbarium/intake.py": INTAKE_PY,
        "tests/__init__.py": "",
        "tests/test_keys.py": TEST_KEYS_PY,
        "tests/test_catalogue.py": TEST_CATALOGUE_PY,
        "tests/test_review.py": TEST_REVIEW_PY,
        "tests/test_intake.py": TEST_INTAKE_PY,
        "README.md": README_MD,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
