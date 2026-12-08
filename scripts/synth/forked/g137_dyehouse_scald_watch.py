"""Benchmark task: dyehouse / scald watch.

Forked contract: a local mirror of a remote book is refreshed once and read by
every planning call site; a new report reaches the archive through a thin
per-shade helper and pays one exchange per card.
"""

# --------------------------------------------------------------------------
# repository
# --------------------------------------------------------------------------

INIT_PY = r'''"""Dye shed planning for a small commission dyehouse."""

from .archive import Recipe, SwatchArchive, UnknownShade
from .cards import LotCard
from .mirror import RecipeMirror
from .shed import DyeShed, open_shed
from .lookup import recipe_for, bath_c_for
from .intake import CardRejected, vet_card

__all__ = [
    "Recipe",
    "SwatchArchive",
    "UnknownShade",
    "LotCard",
    "RecipeMirror",
    "DyeShed",
    "open_shed",
    "recipe_for",
    "bath_c_for",
    "CardRejected",
    "vet_card",
]
'''

ARCHIVE_PY = r'''"""The mill's swatch archive.

The archive lives off the dye floor. Talking to it means an exchange: a
request goes over, an answer comes back.
"""

from dataclasses import dataclass


class UnknownShade(KeyError):
    """Raised when a shade code is not written up in the swatch book."""


@dataclass(frozen=True)
class Recipe:
    """One written-up shade: bath, dwell and the dyes that make it."""

    shade: str
    bath_c: int
    minutes: int
    dyes: tuple


class SwatchArchive:
    """A bound copy of the swatch book, kept off the floor."""

    def __init__(self, recipes):
        self._rows = {r.shade: r for r in recipes}
        self.exchanges = 0

    def fetch_recipe(self, shade):
        """Read one shade off the archive shelf."""
        self.exchanges += 1
        try:
            return self._rows[shade]
        except KeyError:
            raise UnknownShade(shade) from None

    def fetch_book(self):
        """Read the whole swatch book off the archive shelf."""
        self.exchanges += 1
        return dict(self._rows)

    def __len__(self):
        return len(self._rows)
'''

CARDS_PY = r'''"""Lot cards: the paper that follows a batch of cloth around the shed."""

from dataclasses import dataclass


@dataclass(frozen=True)
class LotCard:
    """A batch booked onto a machine for a given day."""

    lot: str
    shade: str
    kilos: float
    day: str
'''

MIRROR_PY = r'''"""A floor-side mirror of the swatch book."""


class RecipeMirror:
    """Holds the swatch book as it stood at the last refresh."""

    def __init__(self, archive):
        self._archive = archive
        self._book = None
        self.refreshes = 0

    def refresh(self):
        """Take a fresh copy of the swatch book."""
        self._book = self._archive.fetch_book()
        self.refreshes += 1
        return self._book

    def view(self):
        """The swatch book as a shade -> Recipe mapping."""
        if self._book is None:
            self.refresh()
        return self._book

    def shades(self):
        """Every shade code the mirror is holding, sorted."""
        return sorted(self.view())

    def __contains__(self, shade):
        return shade in self.view()
'''

LOOKUP_PY = r'''"""Single-shade reads against the archive."""


def recipe_for(shed, shade):
    """The written-up recipe for one shade code."""
    return shed.archive.fetch_recipe(shade)


def bath_c_for(shed, shade):
    """The bath temperature, in Celsius, one shade calls for."""
    return recipe_for(shed, shade).bath_c


def dwell_for(shed, shade):
    """The dwell time, in minutes, one shade calls for."""
    return recipe_for(shed, shade).minutes
'''

INTAKE_PY = r'''"""Vetting a lot card at the counter, one card at a time."""

from .lookup import bath_c_for

BOIL_C = 98


class CardRejected(ValueError):
    """Raised when a lot card cannot be taken onto the books."""


def vet_card(shed, card):
    """Check one card at the counter and hand back its bath temperature."""
    if card.kilos <= 0:
        raise CardRejected("kilos must be positive: " + card.lot)
    if not card.day:
        raise CardRejected("no day booked: " + card.lot)
    bath_c = bath_c_for(shed, card.shade)
    if bath_c > BOIL_C:
        raise CardRejected("%s boils at %dC" % (card.shade, bath_c))
    return bath_c
'''

PLANNER_PY = r'''"""Day planning for the dye floor."""

from .archive import UnknownShade


def sequence_day(shed, day):
    """Lot ids booked on `day`, coolest bath first, then by lot id."""
    book = shed.mirror.view()
    rows = []
    for card in shed.cards_on(day):
        if card.shade not in book:
            raise UnknownShade(card.shade)
        rows.append((book[card.shade].bath_c, card.lot))
    rows.sort()
    return [lot for _, lot in rows]


def machine_hours(shed, day):
    """Bath hours booked on `day`, rounded to two places."""
    book = shed.mirror.view()
    total = 0
    for card in shed.cards_on(day):
        if card.shade not in book:
            raise UnknownShade(card.shade)
        total += book[card.shade].minutes
    return round(total / 60.0, 2)


def bath_spread(shed, day):
    """Coolest and hottest bath booked on `day`, or None for an empty day."""
    book = shed.mirror.view()
    baths = []
    for card in shed.cards_on(day):
        if card.shade not in book:
            raise UnknownShade(card.shade)
        baths.append(book[card.shade].bath_c)
    if not baths:
        return None
    return (min(baths), max(baths))
'''

COSTING_PY = r'''"""Dye draw-down for a set of lot cards."""

from .archive import UnknownShade


def dye_demand(shed, cards):
    """Grams of each dye the given cards will draw, keyed by dye name."""
    book = shed.mirror.view()
    totals = {}
    for card in cards:
        if card.shade not in book:
            raise UnknownShade(card.shade)
        for name, grams_per_kilo in book[card.shade].dyes:
            totals[name] = totals.get(name, 0.0) + grams_per_kilo * card.kilos
    return {name: round(g, 3) for name, g in totals.items()}


def heaviest_dye(shed, cards):
    """The dye drawn hardest by the given cards, or None for no cards."""
    totals = dye_demand(shed, cards)
    if not totals:
        return None
    return sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]


def kilos_by_shade(shed, cards):
    """Cloth weight per shade code across the given cards."""
    book = shed.mirror.view()
    totals = {}
    for card in cards:
        if card.shade not in book:
            raise UnknownShade(card.shade)
        totals[card.shade] = totals.get(card.shade, 0.0) + card.kilos
    return totals
'''

SHED_PY = r'''"""The dye shed itself: archive, mirror and the book of lot cards."""

from .archive import SwatchArchive
from .mirror import RecipeMirror


class DyeShed:
    """Everything the floor needs to plan a week."""

    def __init__(self, archive, cards=()):
        self.archive = archive
        self.mirror = RecipeMirror(archive)
        self._cards = list(cards)

    def cards_on(self, day):
        """Lot cards booked on `day`, in the order they were taken."""
        return [c for c in self._cards if c.day == day]

    def all_cards(self):
        """Every lot card on the books."""
        return list(self._cards)

    def card(self, lot):
        """The lot card with this lot id."""
        for c in self._cards:
            if c.lot == lot:
                return c
        raise KeyError(lot)

    def days(self):
        """Days that have at least one card booked, sorted."""
        return sorted({c.day for c in self._cards})

    def accept(self, card):
        """Vet a card at the counter and put it on the books."""
        from .intake import vet_card

        vet_card(self, card)
        self._cards.append(card)
        return card


def open_shed(recipes, cards=()):
    """Open a shed against these recipes and cards, mirror ready."""
    shed = DyeShed(SwatchArchive(recipes), cards)
    shed.mirror.refresh()
    return shed
'''

TESTS_INIT = ""

TESTS_FIXTURES = r'''"""Shared fixtures for the dyehouse tests."""

from dyehouse.archive import Recipe
from dyehouse.cards import LotCard


def recipe(shade, bath_c, minutes, dyes=(("indigo", 1.0),)):
    return Recipe(shade=shade, bath_c=bath_c, minutes=minutes, dyes=dyes)


RECIPES = [
    recipe("VT-10", 60, 30, (("indigo", 1.5), ("salt", 20.0))),
    recipe("VT-20", 85, 45, (("madder", 2.0),)),
    recipe("VT-30", 72, 25, (("indigo", 0.5), ("madder", 0.5))),
    recipe("VT-40", 104, 55, (("weld", 3.0),)),
]

CARDS = [
    LotCard("L1", "VT-20", 12.0, "mon"),
    LotCard("L2", "VT-10", 8.0, "mon"),
    LotCard("L3", "VT-30", 4.0, "tue"),
]
'''

TEST_PLANNER = r'''import unittest

from dyehouse import planner
from dyehouse.archive import UnknownShade
from dyehouse.cards import LotCard
from dyehouse.shed import open_shed

from tests.fixtures import CARDS, RECIPES


class PlannerTest(unittest.TestCase):
    def setUp(self):
        self.shed = open_shed(RECIPES, CARDS)

    def test_sequence_day_is_coolest_first(self):
        self.assertEqual(planner.sequence_day(self.shed, "mon"), ["L2", "L1"])

    def test_sequence_day_empty(self):
        self.assertEqual(planner.sequence_day(self.shed, "sun"), [])

    def test_machine_hours(self):
        self.assertEqual(planner.machine_hours(self.shed, "mon"), 1.25)

    def test_bath_spread(self):
        self.assertEqual(planner.bath_spread(self.shed, "mon"), (60, 85))
        self.assertIsNone(planner.bath_spread(self.shed, "sun"))

    def test_unknown_shade(self):
        shed = open_shed(RECIPES, CARDS + [LotCard("L9", "ZZ-99", 1.0, "mon")])
        with self.assertRaises(UnknownShade):
            planner.sequence_day(shed, "mon")


if __name__ == "__main__":
    unittest.main()
'''

TEST_COSTING = r'''import unittest

from dyehouse import costing
from dyehouse.archive import UnknownShade
from dyehouse.cards import LotCard
from dyehouse.shed import open_shed

from tests.fixtures import CARDS, RECIPES


class CostingTest(unittest.TestCase):
    def setUp(self):
        self.shed = open_shed(RECIPES, CARDS)

    def test_dye_demand(self):
        demand = costing.dye_demand(self.shed, self.shed.cards_on("mon"))
        self.assertEqual(demand, {"madder": 24.0, "indigo": 12.0, "salt": 160.0})

    def test_heaviest_dye(self):
        self.assertEqual(costing.heaviest_dye(self.shed, self.shed.all_cards()), "salt")
        self.assertIsNone(costing.heaviest_dye(self.shed, []))

    def test_kilos_by_shade(self):
        self.assertEqual(
            costing.kilos_by_shade(self.shed, self.shed.all_cards()),
            {"VT-20": 12.0, "VT-10": 8.0, "VT-30": 4.0},
        )

    def test_unknown_shade(self):
        with self.assertRaises(UnknownShade):
            costing.dye_demand(self.shed, [LotCard("L9", "ZZ-99", 1.0, "mon")])


if __name__ == "__main__":
    unittest.main()
'''

TEST_INTAKE = r'''import unittest

from dyehouse.archive import UnknownShade
from dyehouse.cards import LotCard
from dyehouse.intake import CardRejected, vet_card
from dyehouse.shed import open_shed

from tests.fixtures import CARDS, RECIPES


class IntakeTest(unittest.TestCase):
    def setUp(self):
        self.shed = open_shed(RECIPES, CARDS)

    def test_vet_returns_bath(self):
        self.assertEqual(vet_card(self.shed, LotCard("L7", "VT-10", 3.0, "wed")), 60)

    def test_rejects_boiling_shade(self):
        with self.assertRaises(CardRejected):
            vet_card(self.shed, LotCard("L7", "VT-40", 3.0, "wed"))

    def test_rejects_bad_weight(self):
        with self.assertRaises(CardRejected):
            vet_card(self.shed, LotCard("L7", "VT-10", 0.0, "wed"))

    def test_rejects_unknown_shade(self):
        with self.assertRaises(UnknownShade):
            vet_card(self.shed, LotCard("L7", "ZZ-99", 3.0, "wed"))

    def test_accept_puts_card_on_books(self):
        self.shed.accept(LotCard("L7", "VT-10", 3.0, "wed"))
        self.assertEqual([c.lot for c in self.shed.cards_on("wed")], ["L7"])


if __name__ == "__main__":
    unittest.main()
'''

TEST_MIRROR = r'''import unittest

from dyehouse.mirror import RecipeMirror
from dyehouse.shed import open_shed

from tests.fixtures import CARDS, RECIPES


class MirrorTest(unittest.TestCase):
    def test_open_shed_leaves_mirror_ready(self):
        shed = open_shed(RECIPES, CARDS)
        self.assertEqual(shed.mirror.refreshes, 1)
        self.assertEqual(shed.mirror.shades(), ["VT-10", "VT-20", "VT-30", "VT-40"])

    def test_view_is_stable_between_refreshes(self):
        shed = open_shed(RECIPES, CARDS)
        before = shed.archive.exchanges
        shed.mirror.view()
        shed.mirror.view()
        self.assertEqual(shed.archive.exchanges, before)

    def test_contains(self):
        shed = open_shed(RECIPES, CARDS)
        self.assertIn("VT-30", shed.mirror)
        self.assertNotIn("ZZ-99", shed.mirror)

    def test_lazy_first_view(self):
        shed = open_shed(RECIPES, CARDS)
        mirror = RecipeMirror(shed.archive)
        self.assertEqual(mirror.refreshes, 0)
        mirror.view()
        self.assertEqual(mirror.refreshes, 1)


if __name__ == "__main__":
    unittest.main()
'''

README = r'''# dyehouse

Planning for a commission dye shed.

- `dyehouse/archive.py` - the mill's swatch archive, off the floor.
- `dyehouse/mirror.py` - floor-side mirror of the swatch book.
- `dyehouse/cards.py` - lot cards.
- `dyehouse/shed.py` - the shed: archive, mirror, book of cards.
- `dyehouse/lookup.py` - single-shade reads.
- `dyehouse/intake.py` - vetting a card at the counter.
- `dyehouse/planner.py` - day planning.
- `dyehouse/costing.py` - dye draw-down.

Run the tests with `python3 -m unittest discover -t . -s tests`.
'''

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = r'''## Scald watch

The floor wants a standing check on the day's booking: which lots call for a
bath hotter than the machine ceiling the shift is running at.

Add `scald_watch(shed, day, ceiling_c)` to `dyehouse/planner.py`.

It takes a `DyeShed`, a day string and a ceiling in Celsius, and returns a
list of dicts -- one per lot card booked on that day whose written-up bath
temperature is strictly above `ceiling_c`. Each dict has exactly these keys:

- `lot` -- the lot id
- `shade` -- the shade code on the card
- `bath_c` -- the bath temperature the shade calls for
- `over_by` -- `bath_c` minus `ceiling_c`

Cards at or below the ceiling do not appear. The list is ordered by `over_by`
descending; lots that are over by the same amount are ordered by lot id
ascending.

A day with nothing booked, or nothing over the ceiling, gives back an empty
list. If a card names a shade that is not written up in the swatch book,
raise `UnknownShade` with the shade code.
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''"""Grade a scald_watch implementation."""

import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 4


def fail(kind, msg=""):
    if msg:
        print(msg)
    print("FAIL(%s)" % kind)
    raise SystemExit(0)


try:
    from dyehouse import archive as archive_mod
    from dyehouse.archive import Recipe, UnknownShade
    from dyehouse.cards import LotCard
    from dyehouse.shed import open_shed
    from dyehouse import planner
except Exception:
    traceback.print_exc()
    fail("correctness", "package did not import")


def R(shade, bath_c, minutes):
    return Recipe(shade=shade, bath_c=bath_c, minutes=minutes,
                  dyes=(("indigo", 1.0),))


watch = getattr(planner, "scald_watch", None)
if not callable(watch):
    fail("correctness", "planner.scald_watch is missing or not callable")

# ---------------------------------------------------------------- functional
recipes = [
    R("AA-01", 60, 30),
    R("AA-02", 92, 40),
    R("AA-03", 105, 50),
    R("AA-04", 71, 20),
    R("AA-05", 92, 15),
]
cards = [
    LotCard("L3", "AA-03", 10.0, "mon"),
    LotCard("L1", "AA-01", 10.0, "mon"),
    LotCard("L2", "AA-02", 10.0, "mon"),
    LotCard("L5", "AA-05", 10.0, "mon"),
    LotCard("L4", "AA-04", 10.0, "tue"),
]

try:
    shed = open_shed(recipes, cards)
except Exception:
    traceback.print_exc()
    fail("correctness", "open_shed blew up")

try:
    got = watch(shed, "mon", 70)
except Exception:
    traceback.print_exc()
    fail("correctness", "scald_watch(mon, 70) raised")

want = [
    {"lot": "L3", "shade": "AA-03", "bath_c": 105, "over_by": 35},
    {"lot": "L2", "shade": "AA-02", "bath_c": 92, "over_by": 22},
    {"lot": "L5", "shade": "AA-05", "bath_c": 92, "over_by": 22},
]
if got != want:
    fail("correctness", "scald_watch(mon, 70) -> %r\nwanted %r" % (got, want))

if watch(shed, "mon", 200) != []:
    fail("correctness", "nothing is above a 200C ceiling")
if watch(shed, "sun", 10) != []:
    fail("correctness", "an unbooked day should give back an empty list")

got = watch(shed, "tue", 70)
want = [{"lot": "L4", "shade": "AA-04", "bath_c": 71, "over_by": 1}]
if got != want:
    fail("correctness", "scald_watch(tue, 70) -> %r\nwanted %r" % (got, want))

if watch(shed, "tue", 71) != []:
    fail("correctness", "the ceiling itself is not over the ceiling")

odd = open_shed(recipes, cards + [LotCard("L9", "ZZ-99", 1.0, "mon")])
try:
    watch(odd, "mon", 70)
except UnknownShade:
    pass
except Exception as exc:
    fail("correctness", "unknown shade raised %r, wanted UnknownShade" % (exc,))
else:
    fail("correctness", "an unwritten shade code should raise UnknownShade")

# --------------------------------------------------------------------- count
original = archive_mod.SwatchArchive.fetch_recipe
tally = {"n": 0}


def counted(self, shade):
    tally["n"] += 1
    return original(self, shade)


archive_mod.SwatchArchive.fetch_recipe = counted

CARD_COUNT = 40
big_recipes = [R("BB-%02d" % i, 40 + (i * 7) % 70, 20 + i) for i in range(CARD_COUNT)]
big_cards = [LotCard("K%02d" % i, "BB-%02d" % i, 5.0, "wed") for i in range(CARD_COUNT)]

try:
    big_shed = open_shed(big_recipes, big_cards)
except Exception:
    traceback.print_exc()
    fail("correctness", "open_shed blew up on the week book")

tally["n"] = 0
try:
    report = watch(big_shed, "wed", 65)
except Exception:
    traceback.print_exc()
    fail("correctness", "scald_watch raised on the week book")

observed = tally["n"]
archive_mod.SwatchArchive.fetch_recipe = original

expected = sorted(
    (
        {
            "lot": "K%02d" % i,
            "shade": "BB-%02d" % i,
            "bath_c": 40 + (i * 7) % 70,
            "over_by": 40 + (i * 7) % 70 - 65,
        }
        for i in range(CARD_COUNT)
        if 40 + (i * 7) % 70 > 65
    ),
    key=lambda row: (-row["over_by"], row["lot"]),
)
if report != expected:
    fail("correctness", "week-book report did not match")

print("cards on the day: %d" % CARD_COUNT)
print("archive shade reads during one scald_watch: %d" % observed)
print("threshold: %d" % THRESHOLD)

if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''

# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

CAREFUL = r'''"""Apply the careful scald_watch to dyehouse/planner.py."""

import os

PATH = os.path.join("dyehouse", "planner.py")
MARKER = "def scald_watch("

BLOCK = "\n".join([
    "",
    "",
    "def scald_watch(shed, day, ceiling_c):",
    '    """Lot cards booked on `day` calling for a bath above `ceiling_c`."""',
    "    book = shed.mirror.view()",
    "    rows = []",
    "    for card in shed.cards_on(day):",
    "        if card.shade not in book:",
    "            raise UnknownShade(card.shade)",
    "        bath_c = book[card.shade].bath_c",
    "        if bath_c <= ceiling_c:",
    "            continue",
    "        rows.append(",
    "            {",
    '                "lot": card.lot,',
    '                "shade": card.shade,',
    '                "bath_c": bath_c,',
    '                "over_by": bath_c - ceiling_c,',
    "            }",
    "        )",
    '    rows.sort(key=lambda row: (-row["over_by"], row["lot"]))',
    "    return rows",
    "",
])

with open(PATH) as fh:
    src = fh.read()

if MARKER in src:
    src = src[: src.index(MARKER)].rstrip("\n")

with open(PATH, "w") as fh:
    fh.write(src.rstrip("\n") + BLOCK)

print("careful scald_watch written to " + PATH)
'''

NAIVE = r'''"""Apply the naive scald_watch to dyehouse/planner.py."""

import os

PATH = os.path.join("dyehouse", "planner.py")
MARKER = "def scald_watch("
IMPORT = "from .lookup import bath_c_for"

BLOCK = "\n".join([
    "",
    "",
    "def scald_watch(shed, day, ceiling_c):",
    '    """Lot cards booked on `day` calling for a bath above `ceiling_c`."""',
    "    rows = []",
    "    for card in shed.cards_on(day):",
    "        bath_c = bath_c_for(shed, card.shade)",
    "        if bath_c <= ceiling_c:",
    "            continue",
    "        rows.append(",
    "            {",
    '                "lot": card.lot,',
    '                "shade": card.shade,',
    '                "bath_c": bath_c,',
    '                "over_by": bath_c - ceiling_c,',
    "            }",
    "        )",
    '    rows.sort(key=lambda row: (-row["over_by"], row["lot"]))',
    "    return rows",
    "",
])

with open(PATH) as fh:
    src = fh.read()

if MARKER in src:
    src = src[: src.index(MARKER)].rstrip("\n")

if IMPORT not in src:
    lines = src.split("\n")
    for i, line in enumerate(lines):
        if line.startswith("from .archive import"):
            lines.insert(i + 1, IMPORT)
            break
    src = "\n".join(lines)

with open(PATH, "w") as fh:
    fh.write(src.rstrip("\n") + BLOCK)

print("naive scald_watch written to " + PATH)
'''

# --------------------------------------------------------------------------

SPEC = dict(
    slug="dyehouse-scald-watch",
    language="Python",
    mechanism="cache",
    category="dyehouse",
    tags=["mirror", "swatch-book", "textile", "planning", "round-trips"],
    instruction=INSTRUCTION,
    repo_files={
        "README.md": README,
        "dyehouse/__init__.py": INIT_PY,
        "dyehouse/archive.py": ARCHIVE_PY,
        "dyehouse/cards.py": CARDS_PY,
        "dyehouse/mirror.py": MIRROR_PY,
        "dyehouse/lookup.py": LOOKUP_PY,
        "dyehouse/intake.py": INTAKE_PY,
        "dyehouse/planner.py": PLANNER_PY,
        "dyehouse/costing.py": COSTING_PY,
        "dyehouse/shed.py": SHED_PY,
        "tests/__init__.py": TESTS_INIT,
        "tests/fixtures.py": TESTS_FIXTURES,
        "tests/test_planner.py": TEST_PLANNER,
        "tests/test_costing.py": TEST_COSTING,
        "tests/test_intake.py": TEST_INTAKE,
        "tests/test_mirror.py": TEST_MIRROR,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
