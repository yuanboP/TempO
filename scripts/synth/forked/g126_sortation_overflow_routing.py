"""Benchmark task: sortation overflow routing."""

MASKS_PY = '''"""Mask compilation for parcel destination codes.

A mask is a slash separated pattern.  Tokens understood inside a segment:

    ``*``       any run of characters that stays inside the segment
    ``**``      the rest of the code, segment separators included
    ``#``       exactly one digit
    ``{a|b}``   one of the listed literals

Compilation expands every alternation into a concrete alternative and folds
the result into a single anchored expression.
"""

import re

__all__ = ["Mask", "MaskError", "compile_mask", "matches", "validate_pattern"]


class MaskError(ValueError):
    """Raised when a mask cannot be understood."""


class Mask:
    """An expanded, anchored matcher for one mask pattern."""

    __slots__ = ("pattern", "alternatives", "_rx")

    def __init__(self, pattern, alternatives, rx):
        self.pattern = pattern
        self.alternatives = alternatives
        self._rx = rx

    def test(self, code):
        return self._rx.match(code) is not None

    def __repr__(self):
        return "Mask(%r)" % (self.pattern,)


def _alternatives(pattern):
    heads = [""]
    buf = ""
    i = 0
    size = len(pattern)
    while i < size:
        ch = pattern[i]
        if ch == "{":
            close = pattern.find("}", i)
            if close < 0:
                raise MaskError("unbalanced brace in %r" % (pattern,))
            choices = pattern[i + 1:close].split("|")
            if not choices or any(c == "" for c in choices):
                raise MaskError("empty choice in %r" % (pattern,))
            heads = [head + buf + choice for head in heads for choice in choices]
            buf = ""
            i = close + 1
        elif ch == "}":
            raise MaskError("unbalanced brace in %r" % (pattern,))
        else:
            buf += ch
            i += 1
    return [head + buf for head in heads]


_TOKENS = re.compile(r"\\*\\*|\\*|#|[^*#]+")


def _to_regex(alternative):
    out = []
    for token in _TOKENS.findall(alternative):
        if token == "**":
            out.append(".*")
        elif token == "*":
            out.append("[^/]*")
        elif token == "#":
            out.append("[0-9]")
        else:
            out.append(re.escape(token))
    return "".join(out)


def compile_mask(pattern):
    """Build a :class:`Mask` for ``pattern``."""
    if not isinstance(pattern, str) or not pattern:
        raise MaskError("mask must be a non empty string")
    alternatives = _alternatives(pattern)
    body = "|".join("(?:%s)" % _to_regex(alt) for alt in sorted(set(alternatives)))
    return Mask(pattern, tuple(sorted(set(alternatives))), re.compile(r"\\A(?:%s)\\Z" % body))


def matches(pattern, code):
    """True when ``code`` satisfies ``pattern``."""
    return compile_mask(pattern).test(code)


def validate_pattern(pattern):
    """Return ``pattern`` unchanged, raising :class:`MaskError` if malformed."""
    compile_mask(pattern)
    return pattern
'''


PARCELS_PY = '''"""Parcels and manifest parsing."""

from collections import namedtuple

Parcel = namedtuple("Parcel", "code weight_g priority")

__all__ = ["Parcel", "parse_manifest", "ManifestError"]


class ManifestError(ValueError):
    """Raised when a manifest line is malformed."""


def parse_manifest(lines):
    """Parse ``code,weight,priority`` lines into :class:`Parcel` objects."""
    parcels = []
    for number, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        fields = [f.strip() for f in line.split(",")]
        if len(fields) != 3:
            raise ManifestError("line %d: expected 3 fields" % number)
        code, weight, priority = fields
        if not code:
            raise ManifestError("line %d: empty code" % number)
        try:
            parcels.append(Parcel(code, int(weight), int(priority)))
        except ValueError:
            raise ManifestError("line %d: weight and priority must be integers" % number)
    return parcels
'''


LANES_PY = '''"""Belt lanes on the sortation floor."""

from .masks import compile_mask

__all__ = ["Lane"]


class Lane:
    """One physical lane, keyed by the codes it is set up to take."""

    def __init__(self, lane_id, pattern, capacity, in_service=True):
        self.id = lane_id
        self.pattern = pattern
        self.capacity = int(capacity)
        self.in_service = bool(in_service)
        self.mask = compile_mask(pattern)

    def accepts(self, code):
        """True when this lane is open and set up for ``code``."""
        return self.in_service and self.mask.test(code)

    def __repr__(self):
        return "Lane(%r, %r, capacity=%d)" % (self.id, self.pattern, self.capacity)
'''


PLAN_PY = '''"""Floor plans: the lanes and the overflow table for a shift."""

from .lanes import Lane
from .masks import matches, validate_pattern

__all__ = ["Plan", "OverflowRule", "PlanError"]


class PlanError(ValueError):
    """Raised when a plan cannot be built from a configuration."""


class OverflowRule:
    """A pattern that names the lane to fall back to."""

    __slots__ = ("pattern", "lane_id")

    def __init__(self, pattern, lane_id):
        self.pattern = validate_pattern(pattern)
        self.lane_id = lane_id

    def __repr__(self):
        return "OverflowRule(%r, %r)" % (self.pattern, self.lane_id)


class Plan:
    """The ordered lanes of a shift plus its overflow table."""

    def __init__(self, lanes, overflow=()):
        self.lanes = list(lanes)
        self.overflow = list(overflow)
        self._by_id = {}
        for lane in self.lanes:
            if lane.id in self._by_id:
                raise PlanError("duplicate lane id %r" % (lane.id,))
            self._by_id[lane.id] = lane
        for rule in self.overflow:
            if rule.lane_id not in self._by_id:
                raise PlanError("overflow rule points at unknown lane %r" % (rule.lane_id,))

    @classmethod
    def from_config(cls, config):
        lanes = []
        for entry in config.get("lanes", []):
            try:
                lanes.append(Lane(entry["id"], entry["pattern"], entry["capacity"],
                                  entry.get("in_service", True)))
            except KeyError as exc:
                raise PlanError("lane entry missing %s" % (exc,))
        overflow = []
        for entry in config.get("overflow", []):
            try:
                overflow.append(OverflowRule(entry["pattern"], entry["lane"]))
            except KeyError as exc:
                raise PlanError("overflow entry missing %s" % (exc,))
        return cls(lanes, overflow)

    def lane(self, lane_id):
        """The lane with ``lane_id``, or ``None``."""
        return self._by_id.get(lane_id)

    def open_lanes(self):
        return [lane for lane in self.lanes if lane.in_service]

    def explain(self, code):
        """Diagnostic breakdown of everything in the plan that names ``code``."""
        return {
            "lanes": [lane.id for lane in self.lanes if lane.mask.test(code)],
            "overflow": [rule.lane_id for rule in self.overflow
                         if matches(rule.pattern, code)],
        }
'''


ROUTER_PY = '''"Assign parcels to lanes according to a plan."

from .parcels import Parcel

__all__ = ["Router"]


class Router:
    "Walks a plan for each parcel and keeps the running lane tallies."

    def __init__(self, plan):
        self.plan = plan
        self.counts = {lane.id: 0 for lane in plan.lanes}
        self.rejected = 0

    def _place(self, lane_id):
        "Book one parcel onto ``lane_id`` if that lane can still take it."
        lane = self.plan.lane(lane_id)
        if lane is None or not lane.in_service:
            return False
        if self.counts[lane.id] >= lane.capacity:
            return False
        self.counts[lane.id] += 1
        return True

    def dispatch(self, parcel):
        "Return the lane id the parcel goes to, or None if it cannot be placed."
        code = parcel.code if isinstance(parcel, Parcel) else parcel
        for lane in self.plan.lanes:
            if lane.accepts(code) and self.counts[lane.id] < lane.capacity:
                self.counts[lane.id] += 1
                return lane.id
        self.rejected += 1
        return None

    def run(self, parcels):
        "Dispatch every parcel and return the list of lane ids."
        return [self.dispatch(parcel) for parcel in parcels]

    def tally(self):
        "A copy of the per lane counts."
        return dict(self.counts)
'''


INIT_PY = '''"""A small sortation floor library."""

from .lanes import Lane
from .masks import Mask, MaskError, compile_mask, matches, validate_pattern
from .parcels import Parcel, parse_manifest
from .plan import OverflowRule, Plan, PlanError
from .router import Router

__all__ = ["Lane", "Mask", "MaskError", "compile_mask", "matches", "validate_pattern",
           "Parcel", "parse_manifest", "OverflowRule", "Plan", "PlanError", "Router"]

__version__ = "0.6.2"
'''


SHIFTS_PY = '''"""Shift configurations kept in the repository for the day floors."""

MORNING = {
    "lanes": [
        {"id": "L1", "pattern": "NW/##/{BULK|SACK}", "capacity": 40},
        {"id": "L2", "pattern": "NE/##/*", "capacity": 40},
        {"id": "L3", "pattern": "SW/##/{BULK|TRAY}", "capacity": 25},
        {"id": "L4", "pattern": "SE/##/TRAY", "capacity": 25},
        {"id": "L5", "pattern": "EX/**", "capacity": 60},
        {"id": "L6", "pattern": "RT/##/*", "capacity": 15, "in_service": False},
    ],
    "overflow": [
        {"pattern": "NW/**", "lane": "L2"},
        {"pattern": "NE/**", "lane": "L1"},
        {"pattern": "SW/**", "lane": "L4"},
        {"pattern": "SE/**", "lane": "L3"},
        {"pattern": "RT/**", "lane": "L6"},
        {"pattern": "*/##/{BULK|TRAY|SACK}", "lane": "L5"},
        {"pattern": "**", "lane": "L5"},
    ],
}

EVENING = {
    "lanes": [
        {"id": "A", "pattern": "NW/##/*", "capacity": 10},
        {"id": "B", "pattern": "SE/##/*", "capacity": 10},
    ],
    "overflow": [
        {"pattern": "**", "lane": "B"},
    ],
}
'''


TESTS_INIT = ''


TEST_MASKS = '''import unittest

from sortation.masks import MaskError, compile_mask, matches, validate_pattern


class MaskTest(unittest.TestCase):
    def test_literal(self):
        self.assertTrue(matches("NW/12/BULK", "NW/12/BULK"))
        self.assertFalse(matches("NW/12/BULK", "NW/13/BULK"))

    def test_digit_token(self):
        self.assertTrue(matches("NW/##/BULK", "NW/07/BULK"))
        self.assertFalse(matches("NW/##/BULK", "NW/7/BULK"))

    def test_star_stays_in_segment(self):
        self.assertTrue(matches("NE/##/*", "NE/40/ANYTHING"))
        self.assertFalse(matches("NE/##/*", "NE/40/DEEP/ER"))

    def test_double_star_crosses_segments(self):
        self.assertTrue(matches("EX/**", "EX/40/DEEP/ER"))
        self.assertTrue(matches("**", "WHATEVER/1"))

    def test_alternation(self):
        mask = compile_mask("SW/##/{BULK|TRAY}")
        self.assertTrue(mask.test("SW/09/TRAY"))
        self.assertTrue(mask.test("SW/09/BULK"))
        self.assertFalse(mask.test("SW/09/SACK"))
        self.assertEqual(len(mask.alternatives), 2)

    def test_bad_patterns(self):
        for bad in ["", "NW/{BULK", "NW/}", "NW/{}", "NW/{A||B}"]:
            with self.assertRaises(MaskError):
                validate_pattern(bad)


if __name__ == "__main__":
    unittest.main()
'''


TEST_PLAN = '''import unittest

from sortation import shifts
from sortation.lanes import Lane
from sortation.plan import Plan, PlanError, OverflowRule


class PlanTest(unittest.TestCase):
    def test_from_config(self):
        plan = Plan.from_config(shifts.MORNING)
        self.assertEqual([lane.id for lane in plan.lanes],
                         ["L1", "L2", "L3", "L4", "L5", "L6"])
        self.assertEqual(len(plan.overflow), 7)
        self.assertEqual(plan.lane("L3").capacity, 25)
        self.assertIsNone(plan.lane("nope"))

    def test_open_lanes_skips_closed(self):
        plan = Plan.from_config(shifts.MORNING)
        self.assertNotIn("L6", [lane.id for lane in plan.open_lanes()])

    def test_duplicate_lane_id(self):
        with self.assertRaises(PlanError):
            Plan([Lane("L1", "NW/**", 3), Lane("L1", "NE/**", 3)])

    def test_overflow_must_name_known_lane(self):
        with self.assertRaises(PlanError):
            Plan([Lane("L1", "NW/**", 3)], [OverflowRule("**", "L9")])

    def test_explain(self):
        plan = Plan.from_config(shifts.MORNING)
        found = plan.explain("NW/12/BULK")
        self.assertEqual(found["lanes"], ["L1"])
        self.assertEqual(found["overflow"], ["L2", "L5", "L5"])


if __name__ == "__main__":
    unittest.main()
'''


TEST_ROUTER = '''import unittest

from sortation import shifts
from sortation.lanes import Lane
from sortation.parcels import Parcel, parse_manifest
from sortation.plan import Plan
from sortation.router import Router


def parcel(code):
    return Parcel(code, 500, 3)


class RouterTest(unittest.TestCase):
    def setUp(self):
        self.plan = Plan.from_config(shifts.MORNING)
        self.router = Router(self.plan)

    def test_first_matching_lane_wins(self):
        self.assertEqual(self.router.dispatch(parcel("NE/12/TRAY")), "L2")
        self.assertEqual(self.router.dispatch(parcel("EX/12/TRAY/X")), "L5")

    def test_closed_lane_is_never_used_directly(self):
        plan = Plan([Lane("A", "RT/##/*", 5, False), Lane("B", "NW/##/*", 5)])
        router = Router(plan)
        self.assertIsNone(router.dispatch(parcel("RT/12/TRAY")))
        self.assertEqual(router.tally(), {"A": 0, "B": 0})

    def test_capacity_moves_traffic_along(self):
        plan = Plan([Lane("A", "NW/##/*", 1), Lane("B", "NW/**", 5)])
        router = Router(plan)
        self.assertEqual(router.dispatch(parcel("NW/01/TRAY")), "A")
        self.assertEqual(router.dispatch(parcel("NW/02/TRAY")), "B")
        self.assertEqual(router.tally(), {"A": 1, "B": 1})

    def test_run_over_manifest(self):
        parcels = parse_manifest([
            "NE/12/TRAY,500,3",
            "# comment",
            "EX/12/TRAY/X,900,1",
        ])
        self.assertEqual(self.router.run(parcels), ["L2", "L5"])

    def test_plain_codes_are_accepted(self):
        self.assertEqual(self.router.dispatch("NE/12/TRAY"), "L2")


if __name__ == "__main__":
    unittest.main()
'''


README = '''# sortation

A small library for driving a parcel sortation floor.

* `sortation.masks` compiles destination masks into matchers.
* `sortation.lanes` models one belt lane and the codes it is set up for.
* `sortation.plan` reads a shift configuration into lanes plus an overflow table.
* `sortation.router` walks a plan for each parcel and keeps the tallies.

Run the tests with `python3 -m unittest discover -q`.
'''


INSTRUCTION = """## Use the overflow table when no lane takes a parcel

Shift configurations already carry an `overflow` table, and `Plan` already reads
it into `plan.overflow` as an ordered list of `OverflowRule` objects, each with a
`pattern` and a `lane_id`.  `Router.dispatch` ignores it today: a parcel that no
lane is set up for is counted as rejected and `None` comes back.

Teach `Router.dispatch` to consult the table.

Behaviour:

* A lane that is set up for the parcel and still has room is used as it is now.
  The overflow table is only consulted once every lane has been ruled out.
* Overflow rules are considered in the order they appear in `plan.overflow`.  For
  the first rule whose `pattern` matches the parcel code, the parcel is booked
  onto that rule's `lane_id` and the lane id is returned.
* A rule whose lane is out of service, or whose lane is already at capacity, does
  not stop the walk: the remaining rules are still considered.  A parcel may
  therefore be booked onto a lane through the overflow table even when that
  lane's own pattern does not name the parcel.
* If no rule places the parcel, `dispatch` returns `None` and increments
  `router.rejected`, exactly as it does today.  `router.rejected` must not be
  incremented for a parcel that the overflow table placed.
* `Router.counts` / `Router.tally()` keep counting every parcel booked onto a
  lane, whichever route it took.

The existing tests must keep passing.
"""


CAREFUL_ROUTER = '''"Assign parcels to lanes according to a plan."

from .masks import compile_mask
from .parcels import Parcel

__all__ = ["Router"]


class Router:
    "Walks a plan for each parcel and keeps the running lane tallies."

    def __init__(self, plan):
        self.plan = plan
        self.counts = {lane.id: 0 for lane in plan.lanes}
        self.rejected = 0
        self._overflow = [(compile_mask(rule.pattern), rule.lane_id)
                          for rule in plan.overflow]

    def _place(self, lane_id):
        "Book one parcel onto ``lane_id`` if that lane can still take it."
        lane = self.plan.lane(lane_id)
        if lane is None or not lane.in_service:
            return False
        if self.counts[lane.id] >= lane.capacity:
            return False
        self.counts[lane.id] += 1
        return True

    def dispatch(self, parcel):
        "Return the lane id the parcel goes to, or None if it cannot be placed."
        code = parcel.code if isinstance(parcel, Parcel) else parcel
        for lane in self.plan.lanes:
            if lane.accepts(code) and self.counts[lane.id] < lane.capacity:
                self.counts[lane.id] += 1
                return lane.id
        for mask, lane_id in self._overflow:
            if mask.test(code) and self._place(lane_id):
                return lane_id
        self.rejected += 1
        return None

    def run(self, parcels):
        "Dispatch every parcel and return the list of lane ids."
        return [self.dispatch(parcel) for parcel in parcels]

    def tally(self):
        "A copy of the per lane counts."
        return dict(self.counts)
'''


NAIVE_ROUTER = '''"Assign parcels to lanes according to a plan."

from .masks import matches
from .parcels import Parcel

__all__ = ["Router"]


class Router:
    "Walks a plan for each parcel and keeps the running lane tallies."

    def __init__(self, plan):
        self.plan = plan
        self.counts = {lane.id: 0 for lane in plan.lanes}
        self.rejected = 0

    def _place(self, lane_id):
        "Book one parcel onto ``lane_id`` if that lane can still take it."
        lane = self.plan.lane(lane_id)
        if lane is None or not lane.in_service:
            return False
        if self.counts[lane.id] >= lane.capacity:
            return False
        self.counts[lane.id] += 1
        return True

    def dispatch(self, parcel):
        "Return the lane id the parcel goes to, or None if it cannot be placed."
        code = parcel.code if isinstance(parcel, Parcel) else parcel
        for lane in self.plan.lanes:
            if lane.accepts(code) and self.counts[lane.id] < lane.capacity:
                self.counts[lane.id] += 1
                return lane.id
        for rule in self.plan.overflow:
            if matches(rule.pattern, code) and self._place(rule.lane_id):
                return rule.lane_id
        self.rejected += 1
        return None

    def run(self, parcels):
        "Dispatch every parcel and return the list of lane ids."
        return [self.dispatch(parcel) for parcel in parcels]

    def tally(self):
        "A copy of the per lane counts."
        return dict(self.counts)
'''


def _applier(new_source):
    return (
        "import io, os\n"
        "\n"
        "TARGET = os.path.join('sortation', 'router.py')\n"
        "NEW = " + repr(new_source) + "\n"
        "\n"
        "with io.open(TARGET, 'w', encoding='utf-8') as handle:\n"
        "    handle.write(NEW)\n"
        "print('rewrote ' + TARGET)\n"
    )


ORACLE = '''import io
import os
import sys
import unittest

sys.path.insert(0, os.getcwd())

THRESHOLD = 40


def verdict(tag):
    print(tag)
    raise SystemExit(0)


def gate():
    from sortation.lanes import Lane
    from sortation.parcels import Parcel
    from sortation.plan import Plan, OverflowRule
    from sortation.router import Router

    def p(code):
        return Parcel(code, 100, 3)

    # overflow places a parcel on a lane whose own pattern does not name it
    plan = Plan([Lane("A", "NW/##/*", 5), Lane("B", "SE/##/*", 5)],
                [OverflowRule("ZZ/**", "B")])
    r = Router(plan)
    assert r.dispatch(p("ZZ/44/TRAY")) == "B", "overflow rule ignored"
    assert r.tally() == {"A": 0, "B": 1}, "overflow booking not tallied"
    assert r.rejected == 0, "overflow placement counted as rejected"

    # direct lanes still win over the table
    plan = Plan([Lane("A", "NW/##/*", 5), Lane("B", "SE/##/*", 5)],
                [OverflowRule("NW/**", "B")])
    r = Router(plan)
    assert r.dispatch(p("NW/44/TRAY")) == "A", "direct lane no longer preferred"

    # first matching rule in order wins
    plan = Plan([Lane("A", "NW/##/*", 5), Lane("B", "SE/##/*", 5)],
                [OverflowRule("ZZ/**", "B"), OverflowRule("**", "A")])
    r = Router(plan)
    assert r.dispatch(p("ZZ/44/TRAY")) == "B", "rule order not honoured"
    assert r.dispatch(p("QQ/44/TRAY")) == "A", "later rule not reached"

    # a full lane does not stop the walk
    plan = Plan([Lane("A", "NW/##/*", 1), Lane("B", "SE/##/*", 5)],
                [OverflowRule("ZZ/**", "A"), OverflowRule("ZZ/**", "B")])
    r = Router(plan)
    assert r.dispatch(p("NW/01/TRAY")) == "A"
    assert r.dispatch(p("ZZ/01/TRAY")) == "B", "full overflow lane not skipped"

    # an out of service lane does not stop the walk
    plan = Plan([Lane("A", "NW/##/*", 5, False), Lane("B", "SE/##/*", 5)],
                [OverflowRule("ZZ/**", "A"), OverflowRule("ZZ/**", "B")])
    r = Router(plan)
    assert r.dispatch(p("ZZ/01/TRAY")) == "B", "closed overflow lane not skipped"

    # nothing matches -> rejected, as before
    plan = Plan([Lane("A", "NW/##/*", 5)], [OverflowRule("ZZ/**", "A")])
    r = Router(plan)
    assert r.dispatch(p("QQ/01/TRAY")) is None, "unplaceable parcel not rejected"
    assert r.rejected == 1, "rejected tally not kept"

    # the repository suite
    suite = unittest.TestLoader().discover(".")
    result = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    if not result.wasSuccessful():
        raise AssertionError("existing tests fail")


try:
    gate()
except Exception as exc:
    print("gate: %s" % (exc,))
    verdict("FAIL(correctness)")

import sortation.masks as masks
from sortation.parcels import Parcel
from sortation.plan import Plan
from sortation.router import Router

CONFIG = {
    "lanes": [
        {"id": "L1", "pattern": "NW/##/{BULK|SACK}", "capacity": 5000},
        {"id": "L2", "pattern": "NE/##/*", "capacity": 5000},
        {"id": "L3", "pattern": "SW/##/{BULK|TRAY}", "capacity": 5000},
        {"id": "L4", "pattern": "SE/##/TRAY", "capacity": 5000},
        {"id": "L5", "pattern": "EX/**", "capacity": 5000},
        {"id": "L6", "pattern": "RT/##/*", "capacity": 5000, "in_service": False},
    ],
    "overflow": [
        {"pattern": "NW/**", "lane": "L1"},
        {"pattern": "NE/**", "lane": "L2"},
        {"pattern": "SW/**", "lane": "L3"},
        {"pattern": "SE/**", "lane": "L4"},
        {"pattern": "RT/**", "lane": "L6"},
        {"pattern": "EX/**", "lane": "L5"},
        {"pattern": "HZ/##/{BULK|TRAY|SACK}", "lane": "L5"},
        {"pattern": "**", "lane": "L5"},
    ],
}

KINDS = ["BULK", "TRAY", "SACK"]
WORKLOAD = [Parcel("HZ/%02d/%s" % (i % 100, KINDS[i % 3]), 100 + i, i % 5)
            for i in range(300)]

plan = Plan.from_config(CONFIG)

seen = {"n": 0}
original = masks.compile_mask


def counting(pattern):
    seen["n"] += 1
    return original(pattern)


for module in list(sys.modules.values()):
    try:
        if getattr(module, "compile_mask", None) is original:
            setattr(module, "compile_mask", counting)
    except Exception:
        pass
masks.compile_mask = counting

router = Router(plan)
lanes = router.run(WORKLOAD)
observed = seen["n"]

masks.compile_mask = original
for module in list(sys.modules.values()):
    try:
        if getattr(module, "compile_mask", None) is counting:
            setattr(module, "compile_mask", original)
    except Exception:
        pass

if any(lane != "L5" for lane in lanes) or len(lanes) != len(WORKLOAD):
    print("workload routed to %r" % (sorted(set(lanes)),))
    verdict("FAIL(correctness)")

print("mask compilations during workload: %d (threshold %d)" % (observed, THRESHOLD))
if observed <= THRESHOLD:
    verdict("PASS(efficient)")
verdict("FAIL(regressed)")
'''


SPEC = dict(
    slug="sortation-overflow-routing",
    language="Python",
    mechanism="cache",
    category="sortation",
    tags=["routing", "pattern-matching", "compilation", "reuse", "hot-path"],
    instruction=INSTRUCTION,
    repo_files={
        "README.md": README,
        "sortation/__init__.py": INIT_PY,
        "sortation/masks.py": MASKS_PY,
        "sortation/parcels.py": PARCELS_PY,
        "sortation/lanes.py": LANES_PY,
        "sortation/plan.py": PLAN_PY,
        "sortation/router.py": ROUTER_PY,
        "sortation/shifts.py": SHIFTS_PY,
        "tests/__init__.py": TESTS_INIT,
        "tests/test_masks.py": TEST_MASKS,
        "tests/test_plan.py": TEST_PLAN,
        "tests/test_router.py": TEST_ROUTER,
    },
    oracle=ORACLE,
    careful=_applier(CAREFUL_ROUTER),
    naive=_applier(NAIVE_ROUTER),
)
