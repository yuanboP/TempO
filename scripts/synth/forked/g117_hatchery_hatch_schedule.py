"""Benchmark task: hatchery incubation-plan reporting.

Fork of the "informer cache vs. per-reconcile LIST" contract:
a whole-catalogue decode that every sibling call site hoists once and indexes,
plus a single-lookup convenience helper that quietly re-decodes the catalogue.
"""

REPO_FILES = {}

REPO_FILES["hatchery/__init__.py"] = r'''
"""Incubation planning for a small poultry hatchery."""

from .store import SpecStore, ProfileRecord
from .profiles import (
    BreedProfile,
    ProfileBook,
    UnknownBreed,
    load_book,
    incubation_days_for,
    tolerance_for,
)
from .trays import Tray, NoRoom
from .planner import Clutch, Placement, Session, plan, estimate_single

__all__ = [
    "SpecStore",
    "ProfileRecord",
    "BreedProfile",
    "ProfileBook",
    "UnknownBreed",
    "load_book",
    "incubation_days_for",
    "tolerance_for",
    "Tray",
    "NoRoom",
    "Clutch",
    "Placement",
    "Session",
    "plan",
    "estimate_single",
]
'''

REPO_FILES["hatchery/store.py"] = r'''
"""Backing store for breed specification sheets.

The sheets arrive as one packed text block per hatchery site.  A site's block
is decoded in full; individual records are not addressable inside it.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ProfileRecord:
    breed: str
    incubation_days: int
    tolerance_days: int
    shell: str
    frame: str


SITE_SHEET = """
# breed | incubation | tolerance | shell | frame
orpington    | 21 | 2 | brown | heavy
sussex       | 21 | 1 | cream | light
leghorn      | 20 | 1 | white | light
marans       | 22 | 2 | dark  | heavy
araucana     | 21 | 2 | blue  | light
wyandotte    | 21 | 1 | brown | heavy
faverolles   | 22 | 3 | cream | heavy
hamburg      | 20 | 1 | white | light
dorking      | 21 | 2 | cream | heavy
campine      | 20 | 2 | white | light
houdan       | 21 | 1 | white | light
crevecoeur   | 22 | 2 | cream | heavy
"""


def _split_row(row):
    return [cell.strip() for cell in row.split("|")]


def _decode_row(row):
    cells = _split_row(row)
    if len(cells) != 5:
        raise ValueError("malformed specification row: %r" % (row,))
    breed, incubation, tolerance, shell, frame = cells
    if not breed:
        raise ValueError("specification row with no breed")
    return ProfileRecord(
        breed=breed,
        incubation_days=int(incubation),
        tolerance_days=int(tolerance),
        shell=shell,
        frame=frame,
    )


class SpecStore:
    """Holds the packed specification sheet for one hatchery site."""

    def __init__(self, sheet=None):
        self._sheet = SITE_SHEET if sheet is None else sheet

    def load_profiles(self):
        """Decode the site sheet and return every breed record it holds."""
        records = []
        seen = set()
        for row in self._sheet.splitlines():
            row = row.strip()
            if not row or row.startswith("#"):
                continue
            record = _decode_row(row)
            if record.breed in seen:
                raise ValueError("duplicate breed in sheet: %s" % record.breed)
            seen.add(record.breed)
            records.append(record)
        if not records:
            raise ValueError("site sheet holds no specification rows")
        return records
'''

REPO_FILES["hatchery/profiles.py"] = r'''
"""Breed profiles read out of a site specification sheet."""

from dataclasses import dataclass


class UnknownBreed(KeyError):
    """Raised when a breed has no row in the site sheet."""


@dataclass(frozen=True)
class BreedProfile:
    breed: str
    incubation_days: int
    tolerance_days: int
    shell: str
    frame: str

    @property
    def heavy(self):
        return self.frame == "heavy"


class ProfileBook:
    """Breed profiles keyed by breed name."""

    def __init__(self, profiles):
        self._by_breed = {p.breed: p for p in profiles}

    def __contains__(self, breed):
        return breed in self._by_breed

    def __len__(self):
        return len(self._by_breed)

    def breeds(self):
        return sorted(self._by_breed)

    def profile(self, breed):
        try:
            return self._by_breed[breed]
        except KeyError:
            raise UnknownBreed(breed)


def _to_profile(record):
    return BreedProfile(
        breed=record.breed,
        incubation_days=record.incubation_days,
        tolerance_days=record.tolerance_days,
        shell=record.shell,
        frame=record.frame,
    )


def load_book(store):
    """Return the :class:`ProfileBook` described by ``store``."""
    return ProfileBook([_to_profile(r) for r in store.load_profiles()])


def incubation_days_for(store, breed):
    """Incubation length, in days, for ``breed`` at ``store``'s site."""
    return load_book(store).profile(breed).incubation_days


def tolerance_for(store, breed):
    """Permitted drift, in days, around ``breed``'s incubation length."""
    return load_book(store).profile(breed).tolerance_days
'''

REPO_FILES["hatchery/trays.py"] = r'''
"""Incubator trays."""

from dataclasses import dataclass


class NoRoom(Exception):
    """Raised when no tray can take a clutch."""


@dataclass(frozen=True)
class Tray:
    id: str
    slots: int

    def __post_init__(self):
        if self.slots <= 0:
            raise ValueError("tray %s has no slots" % self.id)


def total_slots(trays):
    return sum(t.slots for t in trays)


def spacing_for(profile):
    """Extra slots a clutch of this breed needs either side of it."""
    return 2 if profile.heavy else 0
'''

REPO_FILES["hatchery/planner.py"] = r'''
"""Assign clutches to incubator trays."""

from dataclasses import dataclass
import datetime

from . import profiles
from . import trays as trays_mod


@dataclass(frozen=True)
class Clutch:
    code: str
    breed: str
    eggs: int
    set_on: datetime.date


@dataclass(frozen=True)
class Placement:
    clutch: Clutch
    tray: str
    slots: int


class Session:
    """One planning session against a site's store and its trays."""

    def __init__(self, store, trays):
        self.store = store
        self.trays = list(trays)


def plan(session, clutches):
    """Place every clutch in a tray, earliest set date first."""
    book = profiles.load_book(session.store)
    free = {t.id: t.slots for t in session.trays}
    placements = []
    for clutch in sorted(clutches, key=lambda c: (c.set_on, c.code)):
        profile = book.profile(clutch.breed)
        need = clutch.eggs + trays_mod.spacing_for(profile)
        for tray in session.trays:
            if free[tray.id] >= need:
                free[tray.id] -= need
                placements.append(Placement(clutch=clutch, tray=tray.id, slots=need))
                break
        else:
            raise trays_mod.NoRoom(clutch.code)
    return placements


def estimate_single(session, clutch):
    """Latest day this one clutch is expected to be off the tray."""
    days = profiles.incubation_days_for(session.store, clutch.breed)
    drift = profiles.tolerance_for(session.store, clutch.breed)
    return clutch.set_on + datetime.timedelta(days=days + drift)
'''

REPO_FILES["hatchery/validate.py"] = r'''
"""Pre-flight checks on individual clutches."""

from . import profiles


def check_clutch(session, clutch):
    """Return a list of complaints about one clutch, empty if it is fine."""
    problems = []
    if clutch.eggs <= 0:
        problems.append("%s: no eggs" % clutch.code)
    days = profiles.incubation_days_for(session.store, clutch.breed)
    if days > 30:
        problems.append("%s: incubation beyond the season" % clutch.code)
    return problems
'''

REPO_FILES["hatchery/report.py"] = r'''
"""Views over a completed placement plan."""

from . import profiles
from . import trays as trays_mod


def capacity_rows(session, plan):
    """One row per tray: slots used, slots left."""
    book = profiles.load_book(session.store)
    used = {t.id: 0 for t in session.trays}
    for placement in plan:
        profile = book.profile(placement.clutch.breed)
        used[placement.tray] += placement.clutch.eggs + trays_mod.spacing_for(profile)
    rows = []
    for tray in session.trays:
        rows.append(
            {
                "tray": tray.id,
                "used": used[tray.id],
                "left": tray.slots - used[tray.id],
            }
        )
    return rows


def breed_summary(session, plan):
    """One row per breed present in the plan, with its shell colour."""
    book = profiles.load_book(session.store)
    totals = {}
    for placement in plan:
        breed = placement.clutch.breed
        entry = totals.setdefault(breed, {"breed": breed, "clutches": 0, "eggs": 0})
        entry["clutches"] += 1
        entry["eggs"] += placement.clutch.eggs
    rows = []
    for breed in sorted(totals):
        row = dict(totals[breed])
        row["shell"] = book.profile(breed).shell
        rows.append(row)
    return rows


def tolerance_rows(session, plan):
    """One row per placement with the drift permitted around its hatch."""
    book = profiles.load_book(session.store)
    rows = []
    for placement in plan:
        profile = book.profile(placement.clutch.breed)
        rows.append(
            {
                "clutch": placement.clutch.code,
                "tray": placement.tray,
                "drift": profile.tolerance_days,
            }
        )
    rows.sort(key=lambda r: r["clutch"])
    return rows


def heavy_frame_codes(session, plan):
    """Codes of the clutches whose breed needs spacing, in plan order."""
    book = profiles.load_book(session.store)
    codes = []
    for placement in plan:
        if book.profile(placement.clutch.breed).heavy:
            codes.append(placement.clutch.code)
    return codes
'''

REPO_FILES["tests/test_profiles.py"] = r'''
import unittest

from hatchery import profiles
from hatchery.store import SpecStore


class ProfileBookTests(unittest.TestCase):
    def setUp(self):
        self.store = SpecStore()

    def test_book_holds_every_breed(self):
        book = profiles.load_book(self.store)
        self.assertEqual(len(book), 12)
        self.assertIn("leghorn", book)
        self.assertEqual(book.breeds()[0], "araucana")

    def test_profile_fields(self):
        book = profiles.load_book(self.store)
        marans = book.profile("marans")
        self.assertEqual(marans.incubation_days, 22)
        self.assertEqual(marans.tolerance_days, 2)
        self.assertTrue(marans.heavy)
        self.assertFalse(book.profile("leghorn").heavy)

    def test_unknown_breed(self):
        book = profiles.load_book(self.store)
        with self.assertRaises(profiles.UnknownBreed):
            book.profile("emu")

    def test_single_lookups(self):
        self.assertEqual(profiles.incubation_days_for(self.store, "sussex"), 21)
        self.assertEqual(profiles.tolerance_for(self.store, "faverolles"), 3)


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_planner.py"] = r'''
import datetime
import unittest

from hatchery import planner, trays
from hatchery.store import SpecStore
from hatchery.validate import check_clutch


def session():
    return planner.Session(
        SpecStore(),
        [trays.Tray("T1", 40), trays.Tray("T2", 40)],
    )


class PlanTests(unittest.TestCase):
    def test_places_in_set_date_order(self):
        s = session()
        clutches = [
            planner.Clutch("C2", "leghorn", 10, datetime.date(2024, 3, 4)),
            planner.Clutch("C1", "marans", 12, datetime.date(2024, 3, 1)),
        ]
        result = planner.plan(s, clutches)
        self.assertEqual([p.clutch.code for p in result], ["C1", "C2"])
        self.assertEqual(result[0].slots, 14)
        self.assertEqual(result[1].slots, 10)
        self.assertEqual(result[0].tray, "T1")

    def test_spills_into_second_tray(self):
        s = session()
        clutches = [
            planner.Clutch("C1", "leghorn", 30, datetime.date(2024, 3, 1)),
            planner.Clutch("C2", "leghorn", 30, datetime.date(2024, 3, 2)),
        ]
        result = planner.plan(s, clutches)
        self.assertEqual([p.tray for p in result], ["T1", "T2"])

    def test_no_room(self):
        s = planner.Session(SpecStore(), [trays.Tray("T1", 5)])
        with self.assertRaises(trays.NoRoom):
            planner.plan(s, [planner.Clutch("C1", "sussex", 9, datetime.date(2024, 3, 1))])

    def test_estimate_single(self):
        s = session()
        clutch = planner.Clutch("C1", "orpington", 8, datetime.date(2024, 3, 1))
        self.assertEqual(planner.estimate_single(s, clutch), datetime.date(2024, 3, 24))

    def test_validate(self):
        s = session()
        good = planner.Clutch("C1", "sussex", 6, datetime.date(2024, 3, 1))
        bad = planner.Clutch("C2", "sussex", 0, datetime.date(2024, 3, 1))
        self.assertEqual(check_clutch(s, good), [])
        self.assertEqual(len(check_clutch(s, bad)), 1)


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_report.py"] = r'''
import datetime
import unittest

from hatchery import planner, report, trays
from hatchery.store import SpecStore


def build():
    s = planner.Session(
        SpecStore(),
        [trays.Tray("T1", 60), trays.Tray("T2", 60)],
    )
    clutches = [
        planner.Clutch("C1", "marans", 10, datetime.date(2024, 3, 1)),
        planner.Clutch("C2", "leghorn", 8, datetime.date(2024, 3, 2)),
        planner.Clutch("C3", "marans", 6, datetime.date(2024, 3, 3)),
        planner.Clutch("C4", "hamburg", 12, datetime.date(2024, 3, 4)),
    ]
    return s, planner.plan(s, clutches)


class ReportTests(unittest.TestCase):
    def test_capacity_rows(self):
        s, result = build()
        rows = report.capacity_rows(s, result)
        self.assertEqual(rows[0], {"tray": "T1", "used": 40, "left": 20})
        self.assertEqual(rows[1], {"tray": "T2", "used": 0, "left": 60})

    def test_breed_summary(self):
        s, result = build()
        rows = report.breed_summary(s, result)
        self.assertEqual([r["breed"] for r in rows], ["hamburg", "leghorn", "marans"])
        marans = [r for r in rows if r["breed"] == "marans"][0]
        self.assertEqual(marans["clutches"], 2)
        self.assertEqual(marans["eggs"], 16)
        self.assertEqual(marans["shell"], "dark")

    def test_tolerance_rows(self):
        s, result = build()
        rows = report.tolerance_rows(s, result)
        self.assertEqual([r["clutch"] for r in rows], ["C1", "C2", "C3", "C4"])
        self.assertEqual(rows[0]["drift"], 2)
        self.assertEqual(rows[1]["drift"], 1)

    def test_heavy_frame_codes(self):
        s, result = build()
        self.assertEqual(report.heavy_frame_codes(s, result), ["C1", "C3"])


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/__init__.py"] = r'''
"""Test package for the hatchery planner."""
'''

REPO_FILES["README.md"] = r'''
# hatchery

Incubation planning for a small poultry hatchery.

- `hatchery/store.py` -- the site specification sheet and its decoder
- `hatchery/profiles.py` -- breed profiles read out of that sheet
- `hatchery/trays.py` -- incubator trays and their spacing rules
- `hatchery/planner.py` -- assigns clutches to trays
- `hatchery/validate.py` -- pre-flight checks on one clutch
- `hatchery/report.py` -- views over a completed plan

Run the tests with:

    python3 -m unittest discover -s tests -t .
'''


INSTRUCTION = r'''
## Hatch schedule view

`hatchery/report.py` holds the views over a completed placement plan. Add one
more alongside the existing ones:

```python
hatch_schedule(session, plan)
```

It returns a list of dicts, one per placement in `plan`, each with exactly these
keys:

- `"clutch"` -- the clutch code
- `"tray"` -- the id of the tray the clutch was placed in
- `"breed"` -- the clutch's breed
- `"hatch_on"` -- a `datetime.date`: the clutch's `set_on` advanced by the
  breed's incubation days

The rows come back ordered by `"hatch_on"` ascending, ties broken by `"clutch"`
ascending.

A placement whose breed has no row in the site sheet should raise
`hatchery.profiles.UnknownBreed`, which is already what a profile lookup does.

The existing views and tests must keep behaving exactly as they do now.
'''


CAREFUL = r'''
import io, os, re

PATH = os.path.join("hatchery", "report.py")
src = io.open(PATH, encoding="utf-8").read()
src = re.split(r"\ndef hatch_schedule\(", src)[0].rstrip() + "\n"

NEW = """

def hatch_schedule(session, plan):
    \"\"\"One row per placement, ordered by the day the clutch comes off.\"\"\"
    import datetime

    book = profiles.load_book(session.store)
    rows = []
    for placement in plan:
        clutch = placement.clutch
        profile = book.profile(clutch.breed)
        rows.append(
            {
                "clutch": clutch.code,
                "tray": placement.tray,
                "breed": clutch.breed,
                "hatch_on": clutch.set_on
                + datetime.timedelta(days=profile.incubation_days),
            }
        )
    rows.sort(key=lambda r: (r["hatch_on"], r["clutch"]))
    return rows
"""

io.open(PATH, "w", encoding="utf-8").write(src + NEW)
print("careful applied")
'''


NAIVE = r'''
import io, os, re

PATH = os.path.join("hatchery", "report.py")
src = io.open(PATH, encoding="utf-8").read()
src = re.split(r"\ndef hatch_schedule\(", src)[0].rstrip() + "\n"

NEW = """

def hatch_schedule(session, plan):
    \"\"\"One row per placement, ordered by the day the clutch comes off.\"\"\"
    import datetime

    rows = []
    for placement in plan:
        clutch = placement.clutch
        days = profiles.incubation_days_for(session.store, clutch.breed)
        rows.append(
            {
                "clutch": clutch.code,
                "tray": placement.tray,
                "breed": clutch.breed,
                "hatch_on": clutch.set_on + datetime.timedelta(days=days),
            }
        )
    rows.sort(key=lambda r: (r["hatch_on"], r["clutch"]))
    return rows
"""

io.open(PATH, "w", encoding="utf-8").write(src + NEW)
print("naive applied")
'''


ORACLE = r'''
import datetime
import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 5

DAYS = {
    "orpington": 21,
    "sussex": 21,
    "leghorn": 20,
    "marans": 22,
    "araucana": 21,
    "wyandotte": 21,
    "faverolles": 22,
    "hamburg": 20,
    "dorking": 21,
    "campine": 20,
    "houdan": 21,
    "crevecoeur": 22,
}

BREEDS = [
    "orpington", "sussex", "leghorn", "marans", "araucana", "wyandotte",
    "faverolles", "hamburg", "dorking", "campine", "houdan", "crevecoeur",
]

N = 30


def fail(kind, why=""):
    if why:
        sys.stdout.write(why.rstrip() + "\n")
    sys.stdout.write("FAIL(%s)\n" % kind)
    sys.exit(1)


try:
    import hatchery.store as store_mod
    from hatchery import planner, profiles, report, trays
except Exception as exc:  # noqa: BLE001
    fail("correctness", "import failed: %r" % (exc,))

if not hasattr(report, "hatch_schedule"):
    fail("correctness", "report.hatch_schedule is missing")


def workload():
    store = store_mod.SpecStore()
    session = planner.Session(
        store,
        [trays.Tray("T%d" % i, 90) for i in range(1, 7)],
    )
    clutches = []
    for i in range(N):
        clutches.append(
            planner.Clutch(
                code="K%02d" % i,
                breed=BREEDS[(i * 5) % len(BREEDS)],
                eggs=6 + (i % 4),
                set_on=datetime.date(2024, 3, 1) + datetime.timedelta(days=i % 9),
            )
        )
    return session, clutches


# ---------------------------------------------------------------- correctness

session, clutches = workload()
try:
    placements = planner.plan(session, clutches)
except Exception as exc:  # noqa: BLE001
    fail("correctness", "planner.plan raised: %r" % (exc,))

expected = []
for p in placements:
    c = p.clutch
    expected.append(
        {
            "clutch": c.code,
            "tray": p.tray,
            "breed": c.breed,
            "hatch_on": c.set_on + datetime.timedelta(days=DAYS[c.breed]),
        }
    )
expected.sort(key=lambda r: (r["hatch_on"], r["clutch"]))

try:
    got = report.hatch_schedule(session, placements)
except Exception as exc:  # noqa: BLE001
    fail("correctness", "hatch_schedule raised: %r" % (exc,))

if not isinstance(got, list) or len(got) != len(expected):
    fail("correctness", "expected %d rows, got %r" % (len(expected), got))

for i, (g, e) in enumerate(zip(got, expected)):
    if not isinstance(g, dict):
        fail("correctness", "row %d is not a dict: %r" % (i, g))
    if set(g) != set(e):
        fail("correctness", "row %d keys %r, expected %r" % (i, sorted(g), sorted(e)))
    if g != e:
        fail("correctness", "row %d is %r, expected %r" % (i, g, e))

# unknown breed still propagates
bad_session, _ = workload()
bad = planner.Placement(
    clutch=planner.Clutch("KXX", "emu", 4, datetime.date(2024, 3, 1)),
    tray="T1",
    slots=4,
)
try:
    report.hatch_schedule(bad_session, [bad])
except profiles.UnknownBreed:
    pass
except Exception as exc:  # noqa: BLE001
    fail("correctness", "unknown breed raised %r, expected UnknownBreed" % (exc,))
else:
    fail("correctness", "unknown breed did not raise UnknownBreed")

# the pre-existing views must be untouched
check_session, check_clutches = workload()
check_plan = planner.plan(check_session, check_clutches)
if sum(r["used"] for r in report.capacity_rows(check_session, check_plan)) != sum(
    p.slots for p in check_plan
):
    fail("correctness", "capacity_rows no longer agrees with the plan")
if [r["clutch"] for r in report.tolerance_rows(check_session, check_plan)] != sorted(
    p.clutch.code for p in check_plan
):
    fail("correctness", "tolerance_rows no longer agrees with the plan")

# ------------------------------------------------------------------ instrument

calls = [0]
original = store_mod.SpecStore.load_profiles


def counted(self, *args, **kwargs):
    calls[0] += 1
    return original(self, *args, **kwargs)


store_mod.SpecStore.load_profiles = counted

fresh_session, fresh_clutches = workload()
fresh_plan = planner.plan(fresh_session, fresh_clutches)

calls[0] = 0
try:
    report.hatch_schedule(fresh_session, fresh_plan)
except Exception as exc:  # noqa: BLE001
    store_mod.SpecStore.load_profiles = original
    fail("correctness", "instrumented call raised: %r" % (exc,))
store_mod.SpecStore.load_profiles = original

observed = calls[0]
sys.stdout.write(
    "placements=%d sheet_decodes=%d threshold=%d\n" % (len(fresh_plan), observed, THRESHOLD)
)

if observed <= THRESHOLD:
    sys.stdout.write("PASS(efficient)\n")
    sys.exit(0)

sys.stdout.write("FAIL(regressed)\n")
sys.exit(1)
'''


REPO_FILES = {k: v.lstrip("\n") for k, v in REPO_FILES.items()}
INSTRUCTION = INSTRUCTION.lstrip("\n")
CAREFUL = CAREFUL.lstrip("\n")
NAIVE = NAIVE.lstrip("\n")
ORACLE = ORACLE.lstrip("\n")

SPEC = dict(
    slug="hatchery-hatch-schedule",
    language="Python",
    mechanism="cache",
    category="hatchery",
    tags=[
        "hatchery",
        "incubation",
        "reporting",
        "hoisted-lookup",
        "whole-sheet-decode",
        "convenience-helper",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
