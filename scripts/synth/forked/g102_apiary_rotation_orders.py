"""Benchmark task: apiary comb-rotation planning.

Forked contract (from a reconciler that builds a keyed child map once per pass and
reuses it): a tag->frame table is built by `frame_lookup`, every existing batch call
site builds it once and then probes it, and the single-shot helper `find_frame`
rebuilds the whole table per call.  A new batch feature that reaches for `find_frame`
is correct and quadratic.
"""

# --------------------------------------------------------------------------- repo

MODELS_PY = '''"""Record types used across the yard."""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass(frozen=True)
class Frame:
    """A single mounted comb frame."""

    tag: str
    position: int
    comb_age: int = 0
    brood_cells: int = 0
    honey_cells: int = 0


@dataclass
class Hive:
    """A hive body holding frames in slot order."""

    code: str
    frames: List[Frame] = field(default_factory=list)

    def slot_count(self):
        return len(self.frames)


@dataclass(frozen=True)
class ChecklistItem:
    """One line of an inspection checklist."""

    tag: str
    looking_for: str = "brood"


@dataclass(frozen=True)
class InspectionNote:
    tag: str
    outcome: str
    detail: str


@dataclass(frozen=True)
class HarvestRow:
    tag: str
    honey_cells: int
    drawn: bool


@dataclass(frozen=True)
class RotationRequest:
    """A request to see a tagged frame sitting in a particular slot."""

    tag: str
    target_position: int
    reason: str = "routine"


@dataclass(frozen=True)
class MoveOrder:
    tag: str
    status: str
    target_position: int
    from_position: Optional[int]
    comb_age: Optional[int]
    reason: str


@dataclass
class RotationPlan:
    orders: List[MoveOrder]
    moved: int
    untouched: int
'''

MATCHING_PY = '''"""Resolving printed frame tags against the frames actually mounted.

Tags are stencilled by hand, so a tag read off a clipboard rarely matches the tag
recorded on the frame character for character.  Everything in the yard goes through
`normalise_tag` before comparing, and through `frame_lookup` to build the table it
compares against.
"""

_SEPARATORS = " -_./\\\\"


def normalise_tag(tag):
    """Fold a written tag down to its comparable form."""
    if tag is None:
        return ""
    cleaned = []
    for ch in str(tag):
        if ch in _SEPARATORS:
            continue
        cleaned.append(ch.lower())
    return "".join(cleaned)


def frame_lookup(hive):
    """Table every frame in `hive` under the tags it answers to.

    A frame answers to its full stencilled tag and to the bare serial at the end of
    it with leading zeroes stripped, which is what most clipboard notes carry.
    """
    table = {}
    for frame in hive.frames:
        full = normalise_tag(frame.tag)
        table[full] = frame
        serial = full
        while serial and serial[0].isalpha():
            serial = serial[1:]
        serial = serial.lstrip("0")
        if serial and serial not in table:
            table[serial] = frame
    return table


def find_frame(hive, tag):
    """Return the frame in `hive` answering to `tag`, or None."""
    return frame_lookup(hive).get(normalise_tag(tag))


def tags_of(hive):
    """Every stencilled tag mounted in `hive`, in slot order."""
    return [frame.tag for frame in hive.frames]
'''

INSPECTION_PY = '''"""Walking an inspection checklist over one hive."""

from .matching import frame_lookup, normalise_tag
from .models import InspectionNote

LOOKING_FOR = ("brood", "stores", "comb")


def inspect_hive(hive, checklist):
    """Turn a checklist into one note per line, in checklist order."""
    table = frame_lookup(hive)
    notes = []
    for item in checklist:
        frame = table.get(normalise_tag(item.tag))
        if frame is None:
            notes.append(InspectionNote(item.tag, "absent", "no such frame mounted"))
            continue
        notes.append(InspectionNote(item.tag, "seen", _detail(frame, item.looking_for)))
    return notes


def _detail(frame, looking_for):
    if looking_for == "stores":
        return "{} honey cells".format(frame.honey_cells)
    if looking_for == "comb":
        return "comb in its {} season".format(frame.comb_age + 1)
    return "{} brood cells".format(frame.brood_cells)


def absentees(hive, checklist):
    """Checklist tags that no mounted frame answers to."""
    table = frame_lookup(hive)
    return [item.tag for item in checklist if normalise_tag(item.tag) not in table]
'''

HARVEST_PY = '''"""Building the pull list for an extraction run."""

from .matching import frame_lookup, normalise_tag
from .models import HarvestRow

DRAWN_THRESHOLD = 2000


def harvest_manifest(hive, tags):
    """One row per requested tag, in the order the tags were requested."""
    table = frame_lookup(hive)
    rows = []
    for tag in tags:
        frame = table.get(normalise_tag(tag))
        if frame is None:
            rows.append(HarvestRow(tag, 0, False))
            continue
        rows.append(HarvestRow(frame.tag, frame.honey_cells,
                               frame.honey_cells >= DRAWN_THRESHOLD))
    return rows


def total_stores(hive, tags):
    """Honey cells across the requested tags."""
    table = frame_lookup(hive)
    total = 0
    for tag in tags:
        frame = table.get(normalise_tag(tag))
        if frame is not None:
            total += frame.honey_cells
    return total
'''

YARD_PY = '''"""A yard is the set of hives one beekeeper walks."""

from .matching import find_frame, frame_lookup
from .models import Hive


class Yard:
    def __init__(self, hives=None):
        self._hives = {}
        for hive in hives or []:
            self.add(hive)

    def add(self, hive):
        self._hives[hive.code] = hive
        return hive

    def hive(self, code):
        return self._hives.get(code)

    def codes(self):
        return sorted(self._hives)

    def locate(self, code, tag):
        """Where a single frame sits in one hive, or None."""
        hive = self.hive(code)
        if hive is None:
            return None
        return find_frame(hive, tag)

    def census(self):
        """How many distinct frames each hive can answer for."""
        counts = {}
        for code, hive in self._hives.items():
            table = frame_lookup(hive)
            counts[code] = len({id(frame) for frame in table.values()})
        return counts

    def build(self, code, frames=()):
        return self.add(Hive(code, list(frames)))
'''

ROTATION_PY = '''"""Comb rotation: deciding which combs come out and where the rest sit."""

from .matching import find_frame, normalise_tag
from .models import MoveOrder, RotationPlan

RETIRE_AGE = {"spring": 4, "summer": 5, "autumn": 3, "winter": 6}
DEFAULT_RETIRE_AGE = 4


def retire_age_for(season):
    """Seasons in the yard calendar tolerate different comb ages."""
    return RETIRE_AGE.get(season, DEFAULT_RETIRE_AGE)


def is_retirable(frame, season="spring"):
    return frame.comb_age >= retire_age_for(season)


def retirement_list(hive, season="spring"):
    """Mounted frames whose comb has aged out, oldest comb first."""
    aged = [frame for frame in hive.frames if is_retirable(frame, season)]
    return sort_by_comb_age(aged)


def sort_by_comb_age(frames):
    return sorted(frames, key=lambda frame: (-frame.comb_age, frame.position))


def rotation_note(hive, tag):
    """A one-line note about where a single frame sits today."""
    frame = find_frame(hive, tag)
    if frame is None:
        return "{}: not mounted".format(tag)
    return "{}: slot {}, season {}".format(frame.tag, frame.position,
                                           frame.comb_age + 1)


def free_slots(hive, upto=None):
    """Slot numbers below `upto` that no frame currently occupies."""
    if upto is None:
        upto = hive.slot_count()
    taken = {frame.position for frame in hive.frames}
    return [slot for slot in range(upto) if slot not in taken]


def _order(frame, request, status):
    """Build one order line for a request that resolved to `frame`."""
    return MoveOrder(
        tag=request.tag,
        status=status,
        target_position=request.target_position,
        from_position=None if frame is None else frame.position,
        comb_age=None if frame is None else frame.comb_age,
        reason=request.reason,
    )


def _summarise(orders):
    moved = sum(1 for order in orders if order.status == "move")
    untouched = sum(1 for order in orders if order.status == "settled")
    return RotationPlan(orders=orders, moved=moved, untouched=untouched)


def describe_plan(plan):
    return "{} moves, {} left alone, {} lines".format(
        plan.moved, plan.untouched, len(plan.orders))
'''

INIT_PY = '''"""apiary -- record keeping for a small out-apiary."""

from .models import (ChecklistItem, Frame, HarvestRow, Hive, InspectionNote,
                     MoveOrder, RotationPlan, RotationRequest)
from .matching import find_frame, frame_lookup, normalise_tag, tags_of
from .inspection import absentees, inspect_hive
from .harvest import harvest_manifest, total_stores
from .rotation import (free_slots, is_retirable, retirement_list, rotation_note,
                       sort_by_comb_age)
from .yard import Yard

__all__ = [
    "ChecklistItem", "Frame", "HarvestRow", "Hive", "InspectionNote", "MoveOrder",
    "RotationPlan", "RotationRequest", "find_frame", "frame_lookup",
    "normalise_tag", "tags_of", "absentees", "inspect_hive", "harvest_manifest",
    "total_stores", "free_slots", "is_retirable", "retirement_list",
    "rotation_note", "sort_by_comb_age", "Yard",
]
'''

FIXTURES_PY = '''from apiary.models import Frame, Hive


def sample_hive():
    return Hive("OUT-3", [
        Frame("BX-0001", 0, comb_age=1, brood_cells=3100, honey_cells=400),
        Frame("BX-0002", 1, comb_age=4, brood_cells=200, honey_cells=2600),
        Frame("BX-0003", 2, comb_age=0, brood_cells=0, honey_cells=120),
        Frame("BX-0007", 3, comb_age=5, brood_cells=1500, honey_cells=2000),
    ])
'''

TEST_MATCHING_PY = '''from apiary.matching import find_frame, frame_lookup, normalise_tag, tags_of
from tests.fixtures import sample_hive


def test_normalise_drops_separators_and_case():
    assert normalise_tag("BX-0001") == "bx0001"
    assert normalise_tag("bx 0001") == "bx0001"
    assert normalise_tag(None) == ""


def test_lookup_answers_to_full_tag_and_bare_serial():
    table = frame_lookup(sample_hive())
    assert table["bx0002"].position == 1
    assert table["2"].position == 1


def test_find_frame_tolerates_clipboard_spelling():
    hive = sample_hive()
    assert find_frame(hive, "bx 0003").position == 2
    assert find_frame(hive, "BX/0007").comb_age == 5
    assert find_frame(hive, "BX-9999") is None


def test_tags_of_is_slot_order():
    assert tags_of(sample_hive()) == ["BX-0001", "BX-0002", "BX-0003", "BX-0007"]
'''

TEST_INSPECTION_PY = '''from apiary.inspection import absentees, inspect_hive
from apiary.models import ChecklistItem
from tests.fixtures import sample_hive


def test_inspection_keeps_checklist_order():
    checklist = [ChecklistItem("BX-0003"), ChecklistItem("bx0001", "stores"),
                 ChecklistItem("BX-4242")]
    notes = inspect_hive(sample_hive(), checklist)
    assert [note.outcome for note in notes] == ["seen", "seen", "absent"]
    assert notes[1].detail == "400 honey cells"


def test_comb_detail_reports_season():
    notes = inspect_hive(sample_hive(), [ChecklistItem("BX-0007", "comb")])
    assert notes[0].detail == "comb in its 6 season"


def test_absentees_lists_unmatched_tags():
    checklist = [ChecklistItem("BX-0001"), ChecklistItem("BX-4242")]
    assert absentees(sample_hive(), checklist) == ["BX-4242"]
'''

TEST_HARVEST_PY = '''from apiary.harvest import harvest_manifest, total_stores
from tests.fixtures import sample_hive


def test_manifest_rows_follow_request_order():
    rows = harvest_manifest(sample_hive(), ["BX-0002", "BX-4242", "bx 0007"])
    assert [row.tag for row in rows] == ["BX-0002", "BX-4242", "BX-0007"]
    assert [row.drawn for row in rows] == [True, False, True]


def test_missing_tag_rows_are_empty():
    rows = harvest_manifest(sample_hive(), ["nope"])
    assert rows[0].honey_cells == 0 and rows[0].drawn is False


def test_total_stores_skips_unknown_tags():
    assert total_stores(sample_hive(), ["BX-0001", "BX-0003", "nope"]) == 520
'''

TEST_ROTATION_PY = '''from apiary.rotation import (describe_plan, free_slots, is_retirable,
                             retire_age_for, retirement_list, rotation_note,
                             sort_by_comb_age)
from apiary.models import Frame, Hive, MoveOrder, RotationPlan
from tests.fixtures import sample_hive


def test_retire_age_falls_back():
    assert retire_age_for("autumn") == 3
    assert retire_age_for("mud season") == 4


def test_retirement_list_is_oldest_first():
    tags = [frame.tag for frame in retirement_list(sample_hive())]
    assert tags == ["BX-0007", "BX-0002"]


def test_is_retirable_follows_season():
    frame = Frame("BX-0002", 1, comb_age=4)
    assert is_retirable(frame, "autumn") is True
    assert is_retirable(frame, "winter") is False


def test_rotation_note_reads_a_single_frame():
    hive = sample_hive()
    assert rotation_note(hive, "bx 0002") == "BX-0002: slot 1, season 5"
    assert rotation_note(hive, "BX-4242") == "BX-4242: not mounted"


def test_free_slots_reports_gaps():
    hive = Hive("OUT-9", [Frame("BX-0001", 0), Frame("BX-0004", 3)])
    assert free_slots(hive, upto=5) == [1, 2, 4]


def test_sort_by_comb_age_breaks_ties_on_slot():
    frames = [Frame("A", 2, comb_age=3), Frame("B", 1, comb_age=3),
              Frame("C", 0, comb_age=9)]
    assert [f.tag for f in sort_by_comb_age(frames)] == ["C", "B", "A"]


def test_describe_plan_summarises():
    plan = RotationPlan(orders=[MoveOrder("A", "move", 1, 0, 2, "routine")],
                        moved=1, untouched=0)
    assert describe_plan(plan) == "1 moves, 0 left alone, 1 lines"
'''

TEST_YARD_PY = '''from apiary.yard import Yard
from tests.fixtures import sample_hive


def test_yard_locates_a_frame_in_a_named_hive():
    yard = Yard([sample_hive()])
    assert yard.locate("OUT-3", "bx0003").position == 2
    assert yard.locate("OUT-4", "bx0003") is None


def test_codes_are_sorted():
    yard = Yard([sample_hive()])
    yard.build("OUT-1")
    assert yard.codes() == ["OUT-1", "OUT-3"]


def test_census_counts_distinct_frames():
    yard = Yard([sample_hive()])
    assert yard.census() == {"OUT-3": 4}
'''

RUN_TESTS_PY = '''"""Zero-dependency test runner: python3 run_tests.py"""

import importlib
import os
import sys
import traceback

MODULES = ["tests.test_matching", "tests.test_inspection", "tests.test_harvest",
           "tests.test_rotation", "tests.test_yard"]


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    passed = failed = 0
    for name in MODULES:
        module = importlib.import_module(name)
        for attr in sorted(vars(module)):
            if not attr.startswith("test_"):
                continue
            try:
                getattr(module, attr)()
            except Exception:
                failed += 1
                print("FAIL {}.{}".format(name, attr))
                traceback.print_exc()
            else:
                passed += 1
    print("{} passed, {} failed".format(passed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
'''

REPO_FILES = {
    "apiary/__init__.py": INIT_PY,
    "apiary/models.py": MODELS_PY,
    "apiary/matching.py": MATCHING_PY,
    "apiary/inspection.py": INSPECTION_PY,
    "apiary/harvest.py": HARVEST_PY,
    "apiary/rotation.py": ROTATION_PY,
    "apiary/yard.py": YARD_PY,
    "tests/__init__.py": "",
    "tests/fixtures.py": FIXTURES_PY,
    "tests/test_matching.py": TEST_MATCHING_PY,
    "tests/test_inspection.py": TEST_INSPECTION_PY,
    "tests/test_harvest.py": TEST_HARVEST_PY,
    "tests/test_rotation.py": TEST_ROTATION_PY,
    "tests/test_yard.py": TEST_YARD_PY,
    "run_tests.py": RUN_TESTS_PY,
}

# -------------------------------------------------------------------- instruction

INSTRUCTION = """## Rotation orders for a whole batch of requests

The yard book already tells us where a frame sits today. What it will not do is take
a season's worth of rotation requests and say what the beekeeper should actually
carry out at the hive.

Add `plan_rotation(hive, requests)` to `apiary/rotation.py`.

`requests` is a sequence of `RotationRequest(tag, target_position, reason)`. Walk it
in the given order and produce one `MoveOrder` per request, in that same order.
Tags on a rotation sheet are written by hand, so they must resolve the same way any
other written tag in the yard book resolves.

For each request:

* If no mounted frame answers to the request's tag, the order gets
  `status="missing"`, with `from_position` and `comb_age` both `None`.
* Otherwise, if some earlier request in the same sequence already claimed the same
  `target_position`, the order gets `status="contested"`.
* Otherwise, if the frame is already sitting in `target_position`, the order gets
  `status="settled"` and that position is now claimed.
* Otherwise the order gets `status="move"` and that position is now claimed.

A request whose tag is missing, or whose order is contested, does not claim its
target position. Orders that resolved to a frame carry that frame's current slot in
`from_position` and its comb age in `comb_age`; `target_position` and `reason` are
copied from the request, and `tag` is the tag exactly as it was written on the
request.

Return a `RotationPlan` whose `orders` is the list of orders, `moved` is the number
of orders with status `"move"`, and `untouched` is the number with status
`"settled"`.

```python
hive = Hive("OUT-3", [Frame("BX-0001", 0), Frame("BX-0002", 1), Frame("BX-0003", 2)])
plan = plan_rotation(hive, [
    RotationRequest("BX-0003", 0, "retire"),
    RotationRequest("bx 0002", 1, "hold"),
    RotationRequest("BX-4242", 3, "swap"),
    RotationRequest("BX-0001", 0, "shuffle"),
])
[o.status for o in plan.orders]   # ['move', 'settled', 'missing', 'contested']
plan.moved, plan.untouched        # (1, 1)
```
"""

# --------------------------------------------------------------------- references

_CAREFUL_BODY = '''

def plan_rotation(hive, requests):
    """Turn a sequence of rotation requests into the orders to carry out."""
    table = frame_lookup(hive)
    claimed = set()
    orders = []
    for request in requests:
        frame = table.get(normalise_tag(request.tag))
        if frame is None:
            orders.append(_order(None, request, "missing"))
            continue
        if request.target_position in claimed:
            orders.append(_order(frame, request, "contested"))
            continue
        claimed.add(request.target_position)
        if frame.position == request.target_position:
            orders.append(_order(frame, request, "settled"))
        else:
            orders.append(_order(frame, request, "move"))
    return _summarise(orders)
'''

_NAIVE_BODY = '''

def plan_rotation(hive, requests):
    """Turn a sequence of rotation requests into the orders to carry out."""
    claimed = set()
    orders = []
    for request in requests:
        frame = find_frame(hive, request.tag)
        if frame is None:
            orders.append(_order(None, request, "missing"))
            continue
        if request.target_position in claimed:
            orders.append(_order(frame, request, "contested"))
            continue
        claimed.add(request.target_position)
        if frame.position == request.target_position:
            orders.append(_order(frame, request, "settled"))
        else:
            orders.append(_order(frame, request, "move"))
    return _summarise(orders)
'''

_APPLY_TEMPLATE = '''"""Self-applying reference implementation. Run with python3 from the repo root."""

import io
import os

PATH = os.path.join("apiary", "rotation.py")
OLD_IMPORT = "from .matching import find_frame, normalise_tag"
NEW_IMPORT = {new_import!r}
BODY = {body!r}


def main():
    with io.open(PATH, encoding="utf-8") as handle:
        source = handle.read()
    if OLD_IMPORT not in source:
        raise SystemExit("unexpected import line in " + PATH)
    source = source.replace(OLD_IMPORT, NEW_IMPORT, 1)
    if not source.endswith("\\n"):
        source += "\\n"
    source += BODY
    with io.open(PATH, "w", encoding="utf-8") as handle:
        handle.write(source)
    print("applied plan_rotation to " + PATH)


if __name__ == "__main__":
    main()
'''

CAREFUL = _APPLY_TEMPLATE.format(
    new_import="from .matching import find_frame, frame_lookup, normalise_tag",
    body=_CAREFUL_BODY,
)

NAIVE = _APPLY_TEMPLATE.format(
    new_import="from .matching import find_frame, normalise_tag",
    body=_NAIVE_BODY,
)

# ------------------------------------------------------------------------- oracle

ORACLE = r'''"""Grader for the plan_rotation feature. Run with python3 from the repo root."""

import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 8
WORKLOAD = 300


def fail(kind, message):
    print(message)
    print("FAIL({})".format(kind))
    raise SystemExit(1)


try:
    import apiary
    import apiary.matching as matching
    import apiary.rotation as rotation
    from apiary.models import Frame, Hive, RotationRequest
except Exception as exc:  # noqa: BLE001
    fail("correctness", "import failed: {!r}".format(exc))

plan_rotation = getattr(rotation, "plan_rotation", None)
if not callable(plan_rotation):
    fail("correctness", "apiary.rotation.plan_rotation is missing")


# ---------------------------------------------------------------- functional gate
def gate():
    hive = Hive("OUT-3", [
        Frame("BX-0001", 0, comb_age=1),
        Frame("BX-0002", 1, comb_age=4),
        Frame("BX-0003", 2, comb_age=0),
    ])
    requests = [
        RotationRequest("BX-0003", 0, "retire"),
        RotationRequest("bx 0002", 1, "hold"),
        RotationRequest("BX-4242", 3, "swap"),
        RotationRequest("BX-0001", 0, "shuffle"),
    ]
    plan = plan_rotation(hive, requests)
    orders = list(plan.orders)
    assert len(orders) == 4, "expected 4 orders, got {}".format(len(orders))
    assert [o.status for o in orders] == ["move", "settled", "missing", "contested"], \
        "statuses were {}".format([o.status for o in orders])
    assert [o.tag for o in orders] == ["BX-0003", "bx 0002", "BX-4242", "BX-0001"], \
        "tags were {}".format([o.tag for o in orders])
    assert [o.target_position for o in orders] == [0, 1, 3, 0]
    assert [o.from_position for o in orders] == [2, 1, None, 0], \
        "from_position were {}".format([o.from_position for o in orders])
    assert [o.comb_age for o in orders] == [0, 4, None, 1], \
        "comb_age were {}".format([o.comb_age for o in orders])
    assert [o.reason for o in orders] == ["retire", "hold", "swap", "shuffle"]
    assert plan.moved == 1, "moved was {}".format(plan.moved)
    assert plan.untouched == 1, "untouched was {}".format(plan.untouched)

    # a missing tag must not claim its target position
    hive2 = Hive("OUT-4", [Frame("BX-0005", 0, comb_age=2)])
    plan2 = plan_rotation(hive2, [
        RotationRequest("BX-4242", 0, "a"),
        RotationRequest("BX-0005", 0, "b"),
    ])
    assert [o.status for o in plan2.orders] == ["missing", "settled"], \
        "missing tag claimed a slot: {}".format([o.status for o in plan2.orders])
    assert plan2.moved == 0 and plan2.untouched == 1

    # a contested order must not claim the slot either, and bare serials resolve
    hive3 = Hive("OUT-5", [Frame("BX-0009", 0, comb_age=1),
                           Frame("BX-0010", 1, comb_age=2),
                           Frame("BX-0011", 2, comb_age=3)])
    plan3 = plan_rotation(hive3, [
        RotationRequest("9", 2, "x"),
        RotationRequest("BX-0010", 2, "y"),
        RotationRequest("BX/0011", 2, "z"),
    ])
    assert [o.status for o in plan3.orders] == ["move", "contested", "contested"], \
        "statuses were {}".format([o.status for o in plan3.orders])
    assert plan3.orders[0].from_position == 0, "bare serial did not resolve"
    assert plan3.moved == 1 and plan3.untouched == 0

    # empty request sequence
    plan4 = plan_rotation(hive3, [])
    assert list(plan4.orders) == [] and plan4.moved == 0 and plan4.untouched == 0


try:
    gate()
except AssertionError as exc:
    fail("correctness", "behaviour check failed: {}".format(exc))
except Exception as exc:  # noqa: BLE001
    fail("correctness", "behaviour check raised: {!r}".format(exc))


# ----------------------------------------------------- instrumentation (external)
original = matching.frame_lookup
counter = {"calls": 0}


def counted(hive):
    counter["calls"] += 1
    return original(hive)


for module_name, module in list(sys.modules.items()):
    if module_name != "apiary" and not module_name.startswith("apiary."):
        continue
    if module is None:
        continue
    for attribute, value in list(vars(module).items()):
        if value is original:
            setattr(module, attribute, counted)


# ------------------------------------------------------------------- measured run
frames = [Frame("BX-%04d" % i, i, comb_age=i % 7) for i in range(WORKLOAD)]
big_hive = Hive("OUT-BIG", frames)
big_requests = [RotationRequest("BX-%04d" % i, (i + 5) % WORKLOAD, "cycle")
                for i in range(WORKLOAD)]

counter["calls"] = 0
try:
    result = plan_rotation(big_hive, big_requests)
except Exception as exc:  # noqa: BLE001
    fail("correctness", "workload run raised: {!r}".format(exc))

if len(list(result.orders)) != WORKLOAD:
    fail("correctness", "workload produced {} orders, expected {}".format(
        len(list(result.orders)), WORKLOAD))

observed = counter["calls"]
print("frame tables built on the first batch: {}".format(observed))
print("threshold: {}".format(THRESHOLD))
print("workload: {} requests against {} mounted frames".format(WORKLOAD, WORKLOAD))

if observed <= THRESHOLD:
    print("PASS(efficient)")
    raise SystemExit(0)

print("FAIL(regressed)")
raise SystemExit(1)
'''

# ---------------------------------------------------------------------------- spec

SPEC = dict(
    slug="apiary-rotation-orders",
    language="Python",
    mechanism="index",
    category="apiary",
    tags=["dict-index", "quadratic-lookup", "helper-reuse", "batch-resolution",
          "beekeeping", "tag-matching"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
