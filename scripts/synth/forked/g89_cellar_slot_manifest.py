"""Benchmark task: cellar / slot manifest.

Forked contract (pandas groupby factorisation, re-skinned):
    an index over the whole batch is built once and reused by every consumer;
    the obvious implementation of a new per-bottle report reaches for the
    scalar convenience helper instead and rebuilds the index per row.
"""

# --------------------------------------------------------------------------
# repository
# --------------------------------------------------------------------------

INIT_PY = '''"""A small cellar inventory library."""

from .model import Bottle, parse_row
from .appellation import AppellationIndex, appellation_of, build_index, normalise

__all__ = [
    "Bottle",
    "parse_row",
    "AppellationIndex",
    "appellation_of",
    "build_index",
    "normalise",
]
'''

MODEL_PY = '''"""Bottle records as they come off an import sheet."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Bottle:
    """One physical bottle sitting in one slot."""

    tag: str
    rack: str
    position: int
    region: str
    commune: str
    vintage: int | None = None
    format_ml: int = 750


def parse_row(row):
    """Build a :class:`Bottle` from one row of an import sheet.

    ``row`` is a mapping with string values; blank cells are tolerated for the
    optional columns.
    """
    vintage = row.get("vintage", "").strip()
    fmt = row.get("format_ml", "").strip()
    return Bottle(
        tag=row["tag"].strip(),
        rack=row["rack"].strip().upper(),
        position=int(row["position"]),
        region=row["region"].strip(),
        commune=row.get("commune", "").strip(),
        vintage=int(vintage) if vintage else None,
        format_ml=int(fmt) if fmt else 750,
    )


def slot_of(bottle):
    """Physical slot label, e.g. ``"B07"``."""
    return "%s%02d" % (bottle.rack, bottle.position)
'''

APPELLATION_PY = '''"""Canonical appellation keys.

Descriptors reach us from a dozen import sheets with inconsistent spelling,
punctuation and abbreviation.  Everything downstream works from an
:class:`AppellationIndex`: it carries one code per bottle position and one
canonical label per code.
"""

from __future__ import annotations

from dataclasses import dataclass

#: Abbreviations that show up in hand-typed sheets.
SYNONYMS = {
    "st": "saint",
    "ste": "sainte",
    "mt": "mont",
    "dom": "domaine",
    "chat": "chateau",
    "vge": "village",
    "vges": "villages",
}

_SEPARATORS = "-_/\\\\"
_PUNCT = "'`\\".,;:()[]!?"


def normalise(text):
    """Fold one descriptor fragment down to comparable words."""
    lowered = text.lower()
    cleaned = []
    for ch in lowered:
        if ch in _PUNCT:
            continue
        cleaned.append(" " if ch in _SEPARATORS else ch)
    words = ["".join(cleaned).split()]
    return " ".join(SYNONYMS.get(w, w) for w in words[0])


def descriptor(bottle):
    """The raw key a bottle sorts under, before codes are assigned."""
    return normalise(bottle.region) + "|" + normalise(bottle.commune)


def _titlecase(raw):
    parts = [p for p in raw.split("|") if p]
    return " / ".join(" ".join(w.capitalize() for w in p.split()) for p in parts)


def _collate(descriptors):
    """Assign codes to a batch of raw descriptors.

    Returns ``(codes, labels)`` where ``codes`` maps a raw descriptor onto its
    integer code and ``labels`` is the canonical label for each code, in code
    order.
    """
    canonical = {}
    for raw in descriptors:
        if raw not in canonical:
            canonical[raw] = _titlecase(raw)
    ordered = sorted(canonical)
    codes = {}
    labels = []
    for code, raw in enumerate(ordered):
        codes[raw] = code
        labels.append(canonical[raw])
    return codes, labels


@dataclass(frozen=True)
class AppellationIndex:
    """Codes for a batch of bottles plus the label each code stands for."""

    codes: tuple
    labels: tuple

    def groups(self):
        """Map each code onto the positions that carry it."""
        out = {}
        for position, code in enumerate(self.codes):
            out.setdefault(code, []).append(position)
        return out

    def distinct(self):
        return len(self.labels)


def build_index(bottles):
    """Index a batch of bottles by appellation."""
    raws = [descriptor(b) for b in bottles]
    codes, labels = _collate(raws)
    return AppellationIndex(tuple(codes[r] for r in raws), tuple(labels))


def appellation_of(bottle):
    """Canonical appellation label for one bottle."""
    return build_index([bottle]).labels[0]
'''

RACKS_PY = '''"""Rack geometry and shelf level bookkeeping."""

from __future__ import annotations

from .appellation import build_index
from .model import slot_of

#: Racks are eight slots tall in this cellar.
RACK_HEIGHT = 8


def shelf_of(bottle):
    """Which shelf level a slot sits on, counting from the floor."""
    return (bottle.position - 1) // RACK_HEIGHT


def occupancy(bottles):
    """Bottles per rack, keyed by rack letter."""
    counts = {}
    for bottle in bottles:
        counts[bottle.rack] = counts.get(bottle.rack, 0) + 1
    return counts


def rack_breakdown(bottles):
    """For each rack, the appellations stored in it and how many of each."""
    index = build_index(bottles)
    out = {}
    for position, bottle in enumerate(bottles):
        label = index.labels[index.codes[position]]
        shelf = out.setdefault(bottle.rack, {})
        shelf[label] = shelf.get(label, 0) + 1
    return out


def duplicate_slots(bottles):
    """Slots claimed by more than one bottle."""
    seen = {}
    for bottle in bottles:
        seen.setdefault(slot_of(bottle), []).append(bottle.tag)
    return {slot: tags for slot, tags in seen.items() if len(tags) > 1}
'''

REPORTS_PY = '''"""Reports run off the cellar inventory."""

from __future__ import annotations

from .appellation import build_index
from .model import slot_of


def appellation_totals(bottles):
    """Bottle count per canonical appellation, label ordered."""
    index = build_index(bottles)
    totals = {}
    for position, bottle in enumerate(bottles):
        label = index.labels[index.codes[position]]
        totals[label] = totals.get(label, 0) + 1
    return dict(sorted(totals.items()))


def vintage_spread(bottles):
    """Oldest and newest vintage held under each appellation."""
    index = build_index(bottles)
    spread = {}
    for position, bottle in enumerate(bottles):
        if bottle.vintage is None:
            continue
        label = index.labels[index.codes[position]]
        low, high = spread.get(label, (bottle.vintage, bottle.vintage))
        spread[label] = (min(low, bottle.vintage), max(high, bottle.vintage))
    return dict(sorted(spread.items()))


def large_formats(bottles):
    """Anything bigger than a standard bottle, with its appellation."""
    index = build_index(bottles)
    rows = []
    for position, bottle in enumerate(bottles):
        if bottle.format_ml <= 750:
            continue
        label = index.labels[index.codes[position]]
        rows.append((slot_of(bottle), label, bottle.format_ml))
    return rows
'''

INTAKE_PY = '''"""Bench side helpers used when a single bottle is logged in."""

from __future__ import annotations

from .appellation import appellation_of
from .model import parse_row, slot_of


def describe(bottle):
    """One line receipt for a bottle that has just been shelved."""
    year = str(bottle.vintage) if bottle.vintage is not None else "NV"
    return "%s -> %s (%s)" % (slot_of(bottle), appellation_of(bottle), year)


def log_row(row):
    """Parse one import row and hand back the bottle plus its receipt."""
    bottle = parse_row(row)
    return bottle, describe(bottle)
'''

FIXTURES_PY = '''"""Shared sample inventory for the tests."""

from cellar.model import Bottle

SAMPLE = [
    Bottle("t01", "A", 1, "Cotes du Rhone", "Gigondas", 2016),
    Bottle("t02", "A", 2, "cotes-du-rhone", "gigondas", 2018),
    Bottle("t03", "A", 3, "Burgundy", "St Aubin", 2019),
    Bottle("t04", "B", 1, "Burgundy", "Saint Aubin", 2015),
    Bottle("t05", "B", 2, "Loire", "Chinon", None),
    Bottle("t06", "B", 9, "Loire", "Chinon", 2020, 1500),
    Bottle("t07", "C", 4, "Burgundy", "Mt Rachet", 2012, 3000),
]
'''

TEST_APPELLATION = '''import unittest

from cellar.appellation import (
    AppellationIndex,
    appellation_of,
    build_index,
    descriptor,
    normalise,
)
from fixtures import SAMPLE


class NormaliseTests(unittest.TestCase):
    def test_folds_punctuation_and_case(self):
        self.assertEqual(normalise("Cotes-du-Rhone"), "cotes du rhone")
        self.assertEqual(normalise("St. Aubin"), "saint aubin")
        self.assertEqual(normalise("Chateau d'Yquem"), "chateau dyquem")

    def test_synonyms_apply_per_word(self):
        self.assertEqual(normalise("Mt Rachet"), "mont rachet")
        self.assertEqual(normalise("Cotes du Rhone Vges"), "cotes du rhone villages")

    def test_descriptor_joins_region_and_commune(self):
        self.assertEqual(descriptor(SAMPLE[0]), "cotes du rhone|gigondas")


class IndexTests(unittest.TestCase):
    def test_variant_spellings_share_a_code(self):
        index = build_index(SAMPLE)
        self.assertEqual(index.codes[0], index.codes[1])
        self.assertEqual(index.codes[2], index.codes[3])

    def test_labels_are_canonical(self):
        index = build_index(SAMPLE)
        self.assertEqual(index.labels[index.codes[0]], "Cotes Du Rhone / Gigondas")
        self.assertEqual(index.labels[index.codes[2]], "Burgundy / Saint Aubin")

    def test_index_is_positional(self):
        index = build_index(SAMPLE)
        self.assertEqual(len(index.codes), len(SAMPLE))
        self.assertIsInstance(index, AppellationIndex)
        self.assertEqual(index.distinct(), 4)

    def test_groups_collects_positions(self):
        groups = build_index(SAMPLE).groups()
        self.assertEqual(sorted(len(v) for v in groups.values()), [1, 2, 2, 2])

    def test_appellation_of_matches_the_batch_label(self):
        index = build_index(SAMPLE)
        for position, bottle in enumerate(SAMPLE):
            self.assertEqual(
                appellation_of(bottle), index.labels[index.codes[position]]
            )


if __name__ == "__main__":
    unittest.main()
'''

TEST_REPORTS = '''import unittest

from cellar.reports import appellation_totals, large_formats, vintage_spread
from fixtures import SAMPLE


class ReportTests(unittest.TestCase):
    def test_totals_are_label_ordered(self):
        totals = appellation_totals(SAMPLE)
        self.assertEqual(
            list(totals),
            [
                "Burgundy / Mont Rachet",
                "Burgundy / Saint Aubin",
                "Cotes Du Rhone / Gigondas",
                "Loire / Chinon",
            ],
        )
        self.assertEqual(totals["Loire / Chinon"], 2)

    def test_vintage_spread_skips_non_vintage(self):
        spread = vintage_spread(SAMPLE)
        self.assertEqual(spread["Loire / Chinon"], (2020, 2020))
        self.assertEqual(spread["Burgundy / Saint Aubin"], (2015, 2019))

    def test_large_formats_reports_slot_and_label(self):
        self.assertEqual(
            large_formats(SAMPLE),
            [
                ("B09", "Loire / Chinon", 1500),
                ("C04", "Burgundy / Mont Rachet", 3000),
            ],
        )


if __name__ == "__main__":
    unittest.main()
'''

TEST_RACKS = '''import unittest

from cellar.model import Bottle
from cellar.racks import duplicate_slots, occupancy, rack_breakdown, shelf_of
from fixtures import SAMPLE


class RackTests(unittest.TestCase):
    def test_shelf_levels(self):
        self.assertEqual(shelf_of(SAMPLE[0]), 0)
        self.assertEqual(shelf_of(SAMPLE[5]), 1)

    def test_occupancy_counts_per_rack(self):
        self.assertEqual(occupancy(SAMPLE), {"A": 3, "B": 3, "C": 1})

    def test_rack_breakdown_uses_canonical_labels(self):
        breakdown = rack_breakdown(SAMPLE)
        self.assertEqual(
            breakdown["A"],
            {"Cotes Du Rhone / Gigondas": 2, "Burgundy / Saint Aubin": 1},
        )

    def test_duplicate_slots(self):
        doubled = SAMPLE + [Bottle("t99", "A", 1, "Loire", "Chinon", 2021)]
        self.assertEqual(duplicate_slots(doubled), {"A01": ["t01", "t99"]})


if __name__ == "__main__":
    unittest.main()
'''

TEST_INTAKE = '''import unittest

from cellar.intake import describe, log_row
from fixtures import SAMPLE


class IntakeTests(unittest.TestCase):
    def test_describe_single_bottle(self):
        self.assertEqual(
            describe(SAMPLE[0]), "A01 -> Cotes Du Rhone / Gigondas (2016)"
        )

    def test_describe_non_vintage(self):
        self.assertEqual(describe(SAMPLE[4]), "B02 -> Loire / Chinon (NV)")

    def test_log_row_parses_and_describes(self):
        bottle, receipt = log_row(
            {
                "tag": " t42 ",
                "rack": "d",
                "position": "5",
                "region": "Loire",
                "commune": "Chinon",
                "vintage": "2017",
                "format_ml": "",
            }
        )
        self.assertEqual(bottle.tag, "t42")
        self.assertEqual(bottle.rack, "D")
        self.assertEqual(bottle.format_ml, 750)
        self.assertEqual(receipt, "D05 -> Loire / Chinon (2017)")


if __name__ == "__main__":
    unittest.main()
'''

CONFTEST = '''import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
'''

README = """# cellar

A small inventory library for a private wine cellar.

    from cellar import parse_row
    from cellar.reports import appellation_totals

Run the tests from the repository root with:

    python3 -m unittest discover -s tests -t tests
"""

REPO_FILES = {
    "cellar/__init__.py": INIT_PY,
    "cellar/model.py": MODEL_PY,
    "cellar/appellation.py": APPELLATION_PY,
    "cellar/racks.py": RACKS_PY,
    "cellar/reports.py": REPORTS_PY,
    "cellar/intake.py": INTAKE_PY,
    "tests/conftest.py": CONFTEST,
    "tests/fixtures.py": FIXTURES_PY,
    "tests/test_appellation.py": TEST_APPELLATION,
    "tests/test_reports.py": TEST_REPORTS,
    "tests/test_racks.py": TEST_RACKS,
    "tests/test_intake.py": TEST_INTAKE,
    "README.md": README,
}

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = """## Slot manifest for a cellar walk-through

`cellar.reports` can total bottles by appellation and pull out the large
formats, but there is nothing that prints the cellar in physical order for
somebody walking the aisles with a clipboard.

Add `slot_manifest(bottles)` to `cellar/reports.py`.

It returns a list of strings, one per bottle, in the order the bottles were
given. Each line is three fields separated by two spaces:

    "{slot}  {appellation}  {vintage}"

* `slot` is the physical slot label, the same one `large_formats` prints.
* `appellation` is the canonical appellation label for that bottle -- the same
  label `appellation_totals` counts it under.
* `vintage` is the four digit year, or `----` when the bottle has no vintage.

So a 2016 Gigondas in slot A01 renders as::

    A01  Cotes Du Rhone / Gigondas  2016

and a non-vintage Chinon in slot B02 renders as::

    B02  Loire / Chinon  ----

Leave the existing reports alone.
"""

# --------------------------------------------------------------------------
# reference implementations (self applying scripts)
# --------------------------------------------------------------------------

_APPLY_HEAD = '''import io
import os

TARGET = os.path.join("cellar", "reports.py")

with io.open(TARGET, encoding="utf-8") as fh:
    source = fh.read()

assert "def slot_manifest" not in source, "already applied"

with io.open(TARGET, "a", encoding="utf-8") as fh:
    fh.write(ADDITION)

print("applied ->", TARGET)
'''

CAREFUL = '''ADDITION = \'\'\'

def slot_manifest(bottles):
    """Every bottle in shelving order, one line each."""
    index = build_index(bottles)
    lines = []
    for position, bottle in enumerate(bottles):
        label = index.labels[index.codes[position]]
        if bottle.vintage is None:
            year = "----"
        else:
            year = str(bottle.vintage)
        lines.append("%s  %s  %s" % (slot_of(bottle), label, year))
    return lines
\'\'\'

''' + _APPLY_HEAD

NAIVE = '''ADDITION = \'\'\'

def slot_manifest(bottles):
    """Every bottle in shelving order, one line each."""
    lines = []
    for bottle in bottles:
        label = appellation_of(bottle)
        if bottle.vintage is None:
            year = "----"
        else:
            year = str(bottle.vintage)
        lines.append("%s  %s  %s" % (slot_of(bottle), label, year))
    return lines
\'\'\'

import io
import os

TARGET = os.path.join("cellar", "reports.py")

with io.open(TARGET, encoding="utf-8") as fh:
    source = fh.read()

assert "def slot_manifest" not in source, "already applied"

source = source.replace(
    "from .appellation import build_index",
    "from .appellation import appellation_of, build_index",
)

with io.open(TARGET, "w", encoding="utf-8") as fh:
    fh.write(source + ADDITION)

print("applied ->", TARGET)
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''"""Grade cellar/reports.py::slot_manifest.

Run with python3 from the repository root.
"""

import os
import sys

sys.path.insert(0, os.getcwd())

from cellar import appellation as appellation_mod
from cellar import reports as reports_mod
from cellar.appellation import build_index
from cellar.model import Bottle, slot_of

THRESHOLD = 4

REGIONS = [
    ("Cotes du Rhone", "Gigondas"),
    ("cotes-du-rhone", "gigondas"),
    ("Burgundy", "St Aubin"),
    ("Burgundy", "Saint Aubin"),
    ("Loire", "Chinon"),
    ("Loire", "Mt Rachet"),
    ("Alsace", "Riquewihr"),
    ("Bordeaux", "St. Emilion"),
    ("Bordeaux", "Pauillac"),
    ("Jura", "Arbois"),
]

RACKS = "ABCDEFGH"


def workload(n=60):
    out = []
    for i in range(n):
        region, commune = REGIONS[i % len(REGIONS)]
        vintage = None if i % 7 == 3 else 1998 + (i % 22)
        out.append(
            Bottle(
                tag="t%03d" % i,
                rack=RACKS[i % len(RACKS)],
                position=(i % 8) + 1,
                region=region,
                commune=commune,
                vintage=vintage,
                format_ml=1500 if i % 11 == 0 else 750,
            )
        )
    return out


def expected(bottles):
    index = build_index(bottles)
    lines = []
    for position, bottle in enumerate(bottles):
        label = index.labels[index.codes[position]]
        year = "----" if bottle.vintage is None else str(bottle.vintage)
        lines.append("%s  %s  %s" % (slot_of(bottle), label, year))
    return lines


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    fn = getattr(reports_mod, "slot_manifest", None)
    if not callable(fn):
        fail("correctness", "cellar.reports.slot_manifest is missing")

    # --- functional gate -------------------------------------------------
    small = [
        Bottle("a", "A", 1, "Cotes du Rhone", "Gigondas", 2016),
        Bottle("b", "A", 2, "cotes-du-rhone", "gigondas", None),
        Bottle("c", "B", 9, "Burgundy", "St Aubin", 2019, 1500),
    ]
    got = fn(small)
    want = [
        "A01  Cotes Du Rhone / Gigondas  2016",
        "A02  Cotes Du Rhone / Gigondas  ----",
        "B09  Burgundy / Saint Aubin  2019",
    ]
    if list(got) != want:
        fail("correctness", "small case\n  got  %r\n  want %r" % (list(got), want))

    bottles = workload()
    got = fn(bottles)
    want = expected(bottles)
    if list(got) != want:
        for i, (g, w) in enumerate(zip(list(got), want)):
            if g != w:
                fail(
                    "correctness",
                    "workload line %d\n  got  %r\n  want %r" % (i, g, w),
                )
        fail(
            "correctness",
            "workload length: got %d, want %d" % (len(list(got)), len(want)),
        )

    # --- instrumented first use -----------------------------------------
    calls = {"n": 0}
    original = appellation_mod._collate

    def counted(descriptors):
        calls["n"] += 1
        return original(descriptors)

    appellation_mod._collate = counted
    try:
        fn(workload())
    finally:
        appellation_mod._collate = original

    count = calls["n"]
    print("collations on first use: %d (threshold <= %d, workload 60 bottles)"
          % (count, THRESHOLD))
    if count <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
'''

# --------------------------------------------------------------------------

SPEC = dict(
    slug="cellar-slot-manifest",
    language="Python",
    mechanism="index",
    category="cellar",
    tags=[
        "inventory",
        "grouping",
        "canonicalisation",
        "batch-index",
        "report",
        "reuse",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
