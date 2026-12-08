"""Benchmark task: moorage / shift notices."""

_REPO_FILES = {
    'moorage/__init__.py': r'''"""moorage -- slip allocation and tide paperwork for a small marina."""

from .model import Berth, ManifestEntry, Marina, Reservation, canonical

__all__ = ["Berth", "ManifestEntry", "Marina", "Reservation", "canonical"]
''',
    'moorage/model.py': r'''"""Records the harbour office keeps."""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple


def canonical(registration: str) -> str:
    """The comparison form of a registration.

    Skippers write registrations with spaces, hyphens and whatever case they
    feel like; the office compares them stripped and upper.
    """
    return "".join(ch for ch in registration.upper() if ch.isalnum())


@dataclass(frozen=True)
class Berth:
    """A vessel currently sitting in a slip."""

    slip: str
    registration: str
    aliases: Tuple[str, ...] = ()
    draft_m: float = 1.0


@dataclass(frozen=True)
class ManifestEntry:
    """A line of the tide's manifest: who is expected, and where."""

    registration: str
    slip: str
    draft_m: float = 1.0


@dataclass(frozen=True)
class Reservation:
    """A slip held back for a registration that has not arrived yet."""

    registration: str
    slip: str


@dataclass
class Marina:
    name: str
    berths: List[Berth] = field(default_factory=list)
    reservations: List[Reservation] = field(default_factory=list)
    soundings_m: dict = field(default_factory=dict)

    def sounding(self, slip: str) -> Optional[float]:
        return self.soundings_m.get(slip)
''',
    'moorage/index.py': r'''"""Lookups over the berths a marina is currently holding."""

from .model import canonical


def alias_forms(berth):
    """Every registration form `berth` answers to.

    A hull that has been re-registered keeps answering to its old marks, so a
    berth is reachable through its registration and through each alias the
    office has recorded for it.
    """
    forms = [canonical(berth.registration)]
    for alias in berth.aliases:
        form = canonical(alias)
        if form and form not in forms:
            forms.append(form)
    return forms


def occupancy_index(berths):
    """Map every registration form in `berths` to the berth holding it."""
    index = {}
    for berth in berths:
        for form in alias_forms(berth):
            index[form] = berth
    return index


def berth_holding(berths, registration):
    """The berth in `berths` holding `registration`, or None."""
    return occupancy_index(berths).get(canonical(registration))


def reservation_index(reservations):
    """Map registration form to the slip reserved for it."""
    return {canonical(r.registration): r.slip for r in reservations}
''',
    'moorage/reconcile.py': r'''"""Turning a manifest into an actual slip assignment."""

from .index import occupancy_index, reservation_index
from .model import canonical


def plan_moorings(marina, manifest):
    """Assign a slip to every manifest entry.

    A vessel that is already alongside keeps the slip it is in unless the slip
    has already been handed to someone earlier in the manifest; otherwise it
    takes its reserved slip, and failing that the slip the manifest asked for.
    """
    held = occupancy_index(marina.berths)
    reserved = reservation_index(marina.reservations)
    taken = set()
    plan = []
    for entry in manifest:
        form = canonical(entry.registration)
        berth = held.get(form)
        if berth is not None and berth.slip not in taken:
            slip = berth.slip
        elif reserved.get(form) not in (None, *taken):
            slip = reserved[form]
        else:
            slip = entry.slip
        taken.add(slip)
        plan.append((entry.registration, slip))
    return plan


def unclaimed_slips(marina, manifest):
    """Slips held by vessels that no line of the manifest accounts for."""
    held = occupancy_index(marina.berths)
    claimed = set()
    for entry in manifest:
        berth = held.get(canonical(entry.registration))
        if berth is not None:
            claimed.add(berth.slip)
    return sorted(b.slip for b in marina.berths if b.slip not in claimed)
''',
    'moorage/departures.py': r'''"""Ordering vessels off the pontoon on an outgoing tide."""

from .index import occupancy_index
from .model import canonical


def departure_order(marina, registrations):
    """Slips to clear, deepest draft first, then by slip.

    Deep hulls leave while there is still water under them, so they go first.
    """
    held = occupancy_index(marina.berths)
    leaving = []
    for registration in registrations:
        berth = held.get(canonical(registration))
        if berth is not None:
            leaving.append(berth)
    leaving.sort(key=lambda b: (-b.draft_m, b.slip))
    return [b.slip for b in leaving]


def still_alongside(marina, registrations):
    """Registrations from `registrations` the marina is not holding."""
    held = occupancy_index(marina.berths)
    return [r for r in registrations if canonical(r) not in held]
''',
    'moorage/tides.py': r'''"""Depth checks against the surveyed soundings."""

from .index import occupancy_index
from .model import canonical


def grounding_risk(marina, manifest, clearance_m=0.3):
    """Manifest entries whose hull will not clear the bottom of their slip."""
    held = occupancy_index(marina.berths)
    flagged = []
    for entry in manifest:
        berth = held.get(canonical(entry.registration))
        draft = berth.draft_m if berth is not None else entry.draft_m
        sounding = marina.sounding(entry.slip)
        if sounding is not None and sounding - draft < clearance_m:
            flagged.append((entry.registration, entry.slip))
    return flagged
''',
    'moorage/notices.py': r'''"""Paperwork handed to a skipper when a tide's assignment is settled."""

from dataclasses import dataclass
from typing import Optional

from .index import berth_holding, reservation_index
from .model import canonical


@dataclass(frozen=True)
class Notice:
    """What a single registration is being told about this tide."""

    registration: str
    state: str
    from_slip: Optional[str] = None


def berth_notice(marina, registration, slip):
    """The notice for `registration` being assigned to `slip`."""
    berth = berth_holding(marina.berths, registration)
    if berth is None:
        return Notice(registration, "arriving", None)
    if berth.slip == slip:
        return Notice(registration, "holding", berth.slip)
    return Notice(registration, "shifting", berth.slip)


def reservation_notice(marina, registration):
    """The notice for a registration that holds a reservation."""
    slip = reservation_index(marina.reservations).get(canonical(registration))
    if slip is None:
        return Notice(registration, "unreserved", None)
    berth = berth_holding(marina.berths, registration)
    return Notice(registration, "reserved", berth.slip if berth else None)


def render(notice):
    """The one-line form printed on the pontoon board."""
    if notice.state == "arriving":
        return "%s: arriving" % notice.registration
    return "%s: %s from %s" % (notice.registration, notice.state, notice.from_slip)
''',
    'tests/test_moorage.py': r'''import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from moorage.model import Berth, ManifestEntry, Marina, Reservation, canonical
from moorage.index import alias_forms, berth_holding, occupancy_index, reservation_index
from moorage.reconcile import plan_moorings, unclaimed_slips
from moorage.departures import departure_order, still_alongside
from moorage.tides import grounding_risk
from moorage.notices import Notice, berth_notice, render, reservation_notice


def sample_marina():
    return Marina(
        name="Culvert Reach",
        berths=[
            Berth("A1", "GB-1174-K", aliases=("old kestrel",), draft_m=1.8),
            Berth("A2", "gb 2280 t", draft_m=1.1),
            Berth("B4", "IE-9031-M", aliases=("HALCYON II", "ie9031"), draft_m=2.4),
        ],
        reservations=[Reservation("GB-4410-P", "C7")],
        soundings_m={"A1": 3.0, "A2": 1.2, "B4": 3.2, "C7": 4.0},
    )


class TestCanonical(unittest.TestCase):
    def test_strips_and_uppers(self):
        self.assertEqual(canonical("gb-1174 k"), "GB1174K")
        self.assertEqual(canonical("GB1174K"), "GB1174K")


class TestIndex(unittest.TestCase):
    def test_alias_forms_dedupes(self):
        berth = Berth("B4", "IE-9031-M", aliases=("ie 9031 m", "Halcyon II"))
        self.assertEqual(alias_forms(berth), ["IE9031M", "HALCYONII"])

    def test_occupancy_index_reaches_aliases(self):
        index = occupancy_index(sample_marina().berths)
        self.assertEqual(index["OLDKESTREL"].slip, "A1")
        self.assertEqual(index["IE9031"].slip, "B4")

    def test_berth_holding(self):
        marina = sample_marina()
        self.assertEqual(berth_holding(marina.berths, "gb 2280 t").slip, "A2")
        self.assertIsNone(berth_holding(marina.berths, "ZZ-0000-X"))

    def test_reservation_index(self):
        marina = sample_marina()
        self.assertEqual(reservation_index(marina.reservations), {"GB4410P": "C7"})


class TestReconcile(unittest.TestCase):
    def test_keeps_vessels_where_they_sit(self):
        marina = sample_marina()
        manifest = [
            ManifestEntry("old kestrel", "D9"),
            ManifestEntry("GB-2280-T", "A2"),
            ManifestEntry("GB-4410-P", "D1"),
        ]
        self.assertEqual(
            plan_moorings(marina, manifest),
            [("old kestrel", "A1"), ("GB-2280-T", "A2"), ("GB-4410-P", "C7")],
        )

    def test_unclaimed_slips(self):
        marina = sample_marina()
        manifest = [ManifestEntry("ie9031", "B4")]
        self.assertEqual(unclaimed_slips(marina, manifest), ["A1", "A2"])


class TestDepartures(unittest.TestCase):
    def test_deepest_first(self):
        marina = sample_marina()
        order = departure_order(marina, ["GB-2280-T", "old kestrel", "HALCYON II"])
        self.assertEqual(order, ["B4", "A1", "A2"])

    def test_still_alongside(self):
        marina = sample_marina()
        self.assertEqual(still_alongside(marina, ["ie9031", "ZZ0"]), ["ZZ0"])


class TestTides(unittest.TestCase):
    def test_flags_shallow_slip(self):
        marina = sample_marina()
        manifest = [ManifestEntry("GB-2280-T", "A2"), ManifestEntry("ie9031", "B4")]
        self.assertEqual(grounding_risk(marina, manifest), [("GB-2280-T", "A2")])


class TestNotices(unittest.TestCase):
    def test_states(self):
        marina = sample_marina()
        self.assertEqual(
            berth_notice(marina, "old kestrel", "A1"), Notice("old kestrel", "holding", "A1")
        )
        self.assertEqual(
            berth_notice(marina, "ie 9031 m", "C2"), Notice("ie 9031 m", "shifting", "B4")
        )
        self.assertEqual(
            berth_notice(marina, "GB-4410-P", "C7"), Notice("GB-4410-P", "arriving", None)
        )

    def test_reservation_notice(self):
        marina = sample_marina()
        self.assertEqual(
            reservation_notice(marina, "gb4410p"), Notice("gb4410p", "reserved", None)
        )
        self.assertEqual(
            reservation_notice(marina, "GB-2280-T"), Notice("GB-2280-T", "unreserved", None)
        )

    def test_render(self):
        self.assertEqual(render(Notice("X", "arriving", None)), "X: arriving")
        self.assertEqual(render(Notice("X", "shifting", "A1")), "X: shifting from A1")


if __name__ == "__main__":
    unittest.main()
''',
}

_INSTRUCTION = r'''## Shift notices for a whole manifest

`moorage/notices.py` turns a single registration into a `Notice`. The harbourmaster
now works from the tide's manifest and wants the same answer for every line of it.

Add to `moorage/notices.py`:

```python
def shift_notices(marina, manifest):
    ...
```

`manifest` is a list of `ManifestEntry` (see `moorage/model.py`). Return a list of
`Notice`, one per entry, in manifest order:

- `state="arriving"` with `from_slip=None` when the marina is not holding the
  entry's registration.
- `state="holding"` with `from_slip` set to that slip when the marina holds the
  registration in the very slip the entry assigns.
- `state="shifting"` with `from_slip` set to the current slip when the marina holds
  the registration in some other slip.

`Notice.registration` is the registration exactly as the manifest line spells it.

Skippers write registrations however they like, and a berth answers to any alias the
office has recorded against it, so resolve a manifest line the same way
`berth_notice` already resolves one. An empty manifest gives an empty list.
'''

_ORACLE = r'''"""Grader for shift-notices. Run with python3 from the repository root."""

import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 400
BERTH_COUNT = 80
MANIFEST_COUNT = 60


def fail(kind, detail):
    print("detail: " + detail)
    print("FAIL(%s)" % kind)
    raise SystemExit(0)


try:
    from moorage.model import Berth, ManifestEntry, Marina, Reservation
    from moorage import index as index_module
    from moorage import notices as notices_module
except Exception as exc:  # noqa: BLE001
    fail("correctness", "import failed: %r" % (exc,))

shift_notices = getattr(notices_module, "shift_notices", None)
if shift_notices is None:
    fail("correctness", "moorage.notices.shift_notices is missing")


def triple(notice):
    return (
        getattr(notice, "registration", None),
        getattr(notice, "state", None),
        getattr(notice, "from_slip", None),
    )


# ---------------------------------------------------------------- functional

gate_marina = Marina(
    name="Culvert Reach",
    berths=[
        Berth("A1", "GB-1174-K", aliases=("old kestrel",), draft_m=1.8),
        Berth("A2", "gb 2280 t", draft_m=1.1),
        Berth("B4", "IE-9031-M", aliases=("HALCYON II", "ie9031"), draft_m=2.4),
        Berth("C3", "FR-5502-B", aliases=(), draft_m=1.4),
    ],
    reservations=[Reservation("GB-4410-P", "C7")],
    soundings_m={"A1": 3.0, "A2": 1.2, "B4": 3.2, "C7": 4.0},
)

gate_manifest = [
    ManifestEntry("old kestrel", "A1"),
    ManifestEntry("GB-2280-T", "D6"),
    ManifestEntry("HALCYON II", "B4"),
    ManifestEntry("ie 9031 m", "A9"),
    ManifestEntry("GB-4410-P", "C7"),
    ManifestEntry("fr5502b", "C3"),
    ManifestEntry("ZZ-0000-X", "E1"),
]

expected = [
    ("old kestrel", "holding", "A1"),
    ("GB-2280-T", "shifting", "A2"),
    ("HALCYON II", "holding", "B4"),
    ("ie 9031 m", "shifting", "B4"),
    ("GB-4410-P", "arriving", None),
    ("fr5502b", "holding", "C3"),
    ("ZZ-0000-X", "arriving", None),
]

try:
    produced = shift_notices(gate_marina, gate_manifest)
except Exception as exc:  # noqa: BLE001
    fail("correctness", "shift_notices raised %r" % (exc,))

try:
    got = [triple(n) for n in produced]
except TypeError as exc:
    fail("correctness", "shift_notices did not return a sequence: %r" % (exc,))

if got != expected:
    fail("correctness", "expected %r got %r" % (expected, got))

if shift_notices(gate_marina, []) != []:
    fail("correctness", "an empty manifest must give an empty list of notices")

# existing behaviour must survive the edit
from moorage.notices import Notice, berth_notice, render  # noqa: E402
from moorage.departures import departure_order  # noqa: E402

if triple(berth_notice(gate_marina, "ie 9031 m", "C2")) != ("ie 9031 m", "shifting", "B4"):
    fail("correctness", "berth_notice changed behaviour")
if departure_order(gate_marina, ["GB-2280-T", "old kestrel", "HALCYON II"]) != ["B4", "A1", "A2"]:
    fail("correctness", "departure_order changed behaviour")
if render(Notice("X", "arriving", None)) != "X: arriving":
    fail("correctness", "render changed behaviour")

# ------------------------------------------------------------- instrumented

calls = {"n": 0}
original_alias_forms = index_module.alias_forms


def counting_alias_forms(berth):
    calls["n"] += 1
    return original_alias_forms(berth)


index_module.alias_forms = counting_alias_forms

work_marina = Marina(
    name="Culvert Reach",
    berths=[
        Berth(
            "S%03d" % i,
            "GB-%04d-%s" % (1000 + i, chr(65 + i % 26)),
            aliases=("hull %03d" % i,),
            draft_m=1.0 + (i % 7) * 0.2,
        )
        for i in range(BERTH_COUNT)
    ],
    reservations=[],
    soundings_m={},
)
work_manifest = [
    ManifestEntry(
        "gb %04d %s" % (1000 + (i * 7) % BERTH_COUNT, chr(65 + ((i * 7) % BERTH_COUNT) % 26)),
        "S%03d" % ((i * 5) % BERTH_COUNT),
    )
    for i in range(MANIFEST_COUNT)
]

try:
    result = shift_notices(work_marina, work_manifest)
finally:
    index_module.alias_forms = original_alias_forms

if len(result) != MANIFEST_COUNT:
    fail("correctness", "workload produced %d notices, wanted %d" % (len(result), MANIFEST_COUNT))

observed = calls["n"]
print("berths: %d   manifest lines: %d" % (BERTH_COUNT, MANIFEST_COUNT))
print("observed alias_forms calls: %d" % observed)
print("threshold: %d" % THRESHOLD)

if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''

_CAREFUL = r'''import io
import os

PATH = os.path.join("moorage", "notices.py")

OLD_IMPORT = "from .index import berth_holding, reservation_index"
NEW_IMPORT = "from .index import berth_holding, occupancy_index, reservation_index"

BLOCK = """

def shift_notices(marina, manifest):
    # One notice per manifest entry, in manifest order.
    held = occupancy_index(marina.berths)
    notices = []
    for entry in manifest:
        berth = held.get(canonical(entry.registration))
        if berth is None:
            notices.append(Notice(entry.registration, "arriving", None))
        elif berth.slip == entry.slip:
            notices.append(Notice(entry.registration, "holding", berth.slip))
        else:
            notices.append(Notice(entry.registration, "shifting", berth.slip))
    return notices
"""

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

assert OLD_IMPORT in source, "unexpected notices.py"
source = source.replace(OLD_IMPORT, NEW_IMPORT)
if not source.endswith("\n"):
    source += "\n"
source += BLOCK

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("applied careful -> " + PATH)
'''

_NAIVE = r'''import io
import os

PATH = os.path.join("moorage", "notices.py")

BLOCK = """

def shift_notices(marina, manifest):
    # One notice per manifest entry, in manifest order.
    return [berth_notice(marina, entry.registration, entry.slip) for entry in manifest]
"""

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

assert "def berth_notice(" in source, "unexpected notices.py"
if not source.endswith("\n"):
    source += "\n"
source += BLOCK

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("applied naive -> " + PATH)
'''

SPEC = dict(
    slug="moorage-shift-notices",
    language="Python",
    mechanism="index",
    category="moorage",
    tags=["marina", "berth-allocation", "manifest", "lookup-index", "reconciliation"],
    instruction=_INSTRUCTION,
    repo_files=_REPO_FILES,
    oracle=_ORACLE,
    careful=_CAREFUL,
    naive=_NAIVE,
)
