"""Benchmark task: sortation depot -- per-parcel audit trail.

Forked from the Django ORM shape where a compiled query is prepared once per
queryset and reused, and a per-row feature that rebuilds the queryset pays the
compile N times.
"""

# --------------------------------------------------------------------------
# repository
# --------------------------------------------------------------------------

INIT_PY = '''"""Sortation depot: rule-driven lane assignment for inbound parcels."""

from .parcels import Parcel, SERVICE_CLASSES, normalise_postcode
from .rules import Rule, RuleSet, build_matcher
from .yard import Yard, demo_yard
from .profiles import ruleset_for
from .lanes import assign_lane, sort_batch, lane_loads
from .reports import manifest, exception_list

__all__ = [
    "Parcel",
    "SERVICE_CLASSES",
    "normalise_postcode",
    "Rule",
    "RuleSet",
    "build_matcher",
    "Yard",
    "demo_yard",
    "ruleset_for",
    "assign_lane",
    "sort_batch",
    "lane_loads",
    "manifest",
    "exception_list",
]
'''

PARCELS_PY = '''"""Inbound parcel records."""

from dataclasses import dataclass

SERVICE_CLASSES = ("overnight", "ground", "bulk", "returns")


def normalise_postcode(raw):
    """Strip separators and upper-case a postcode."""
    return "".join(ch for ch in raw if ch.isalnum()).upper()


@dataclass(frozen=True)
class Parcel:
    """A single item on the inbound belt."""

    tag: str
    service_class: str
    weight_g: int
    postcode: str
    fragile: bool = False
    declared_value: int = 0

    def __post_init__(self):
        if self.service_class not in SERVICE_CLASSES:
            raise ValueError("unknown service class: %s" % (self.service_class,))
        if self.weight_g < 0:
            raise ValueError("weight must not be negative")

    @property
    def district(self):
        """The leading district portion of the postcode."""
        return normalise_postcode(self.postcode)[:3]
'''

RULES_PY = '''"""Lane rules and the matcher they turn into."""

from dataclasses import dataclass, field

OPS = {
    "eq": lambda a, b: a == b,
    "ne": lambda a, b: a != b,
    "lt": lambda a, b: a < b,
    "le": lambda a, b: a <= b,
    "gt": lambda a, b: a > b,
    "ge": lambda a, b: a >= b,
    "prefix": lambda a, b: str(a).startswith(b),
    "true": lambda a, b: bool(a) is True,
}


@dataclass(frozen=True)
class Rule:
    """One condition that, when met, claims a parcel for a lane."""

    name: str
    attr: str
    op: str
    value: object
    lane: str
    priority: int = 50

    def __post_init__(self):
        if self.op not in OPS:
            raise ValueError("unknown operator: %s" % (self.op,))


def _read(parcel, attr):
    return getattr(parcel, attr)


def _step(rule):
    test = OPS[rule.op]
    attr = rule.attr
    value = rule.value

    def fires(parcel):
        return test(_read(parcel, attr), value)

    return (rule.name, rule.lane, fires)


def build_matcher(ruleset):
    """Turn *ruleset* into a callable returning ``(lane, rule_name)``."""
    ordered = sorted(ruleset.rules, key=lambda r: (r.priority, r.name))
    seen = set()
    steps = []
    for rule in ordered:
        if rule.name in seen:
            raise ValueError("duplicate rule name: %s" % (rule.name,))
        seen.add(rule.name)
        steps.append(_step(rule))
    fallback = ruleset.fallback_lane

    def match(parcel):
        for name, lane, fires in steps:
            if fires(parcel):
                return (lane, name)
        return (fallback, None)

    return match


@dataclass
class RuleSet:
    """An ordered bundle of rules plus the lane used when none of them fire."""

    name: str
    rules: tuple
    fallback_lane: str
    _matcher: object = field(default=None, init=False, repr=False, compare=False)

    def matcher(self):
        if self._matcher is None:
            self._matcher = build_matcher(self)
        return self._matcher

    def lanes(self):
        return tuple(sorted({r.lane for r in self.rules} | {self.fallback_lane}))
'''

YARD_PY = '''"""Yard configuration."""

from dataclasses import dataclass, field

from .rules import Rule


@dataclass
class Yard:
    """A sortation site: its lanes and the rules that feed them."""

    code: str
    fallback_lane: str
    base_rules: tuple = ()
    class_rules: dict = field(default_factory=dict)

    def rules_for_class(self, service_class):
        return tuple(self.class_rules.get(service_class, ()))


def demo_yard():
    """The reference layout used by the sortation tests."""
    base = (
        Rule("oversize", "weight_g", "gt", 30000, "MANUAL", priority=5),
        Rule("valuables", "declared_value", "gt", 50000, "VAULT", priority=8),
        Rule("glass", "fragile", "true", None, "PAD", priority=12),
    )
    per_class = {
        "overnight": (
            Rule("air-north", "district", "prefix", "NR", "AIR1", priority=20),
            Rule("air-rest", "weight_g", "le", 2000, "AIR2", priority=30),
        ),
        "ground": (
            Rule("gnd-west", "district", "prefix", "WV", "G12", priority=20),
            Rule("gnd-light", "weight_g", "le", 5000, "G07", priority=35),
        ),
        "bulk": (
            Rule("bulk-pallet", "weight_g", "ge", 15000, "PLT", priority=15),
            Rule("bulk-sack", "weight_g", "ge", 6000, "SCK", priority=25),
        ),
        "returns": (
            Rule("rtn-valued", "declared_value", "ge", 1000, "RTN1", priority=18),
        ),
    }
    return Yard("BX4", "SPILL", base, per_class)
'''

PROFILES_PY = '''"""Resolving which rules govern a given service class."""

from .rules import RuleSet


def ruleset_for(yard, service_class):
    """Return the rule set that governs *service_class* parcels at *yard*."""
    rules = tuple(yard.base_rules) + yard.rules_for_class(service_class)
    return RuleSet("%s:%s" % (yard.code, service_class), rules, yard.fallback_lane)


def declared_lanes(yard):
    """Every lane the yard can name, across all service classes."""
    lanes = {yard.fallback_lane}
    for rule in yard.base_rules:
        lanes.add(rule.lane)
    for bundle in yard.class_rules.values():
        for rule in bundle:
            lanes.add(rule.lane)
    return tuple(sorted(lanes))
'''

LANES_PY = '''"""Lane assignment over batches of parcels."""

from collections import Counter, defaultdict

from .profiles import ruleset_for


def assign_lane(ruleset, parcel):
    """Resolve one parcel against an already-resolved rule set."""
    return ruleset.matcher()(parcel)


def sort_batch(yard, parcels):
    """Group parcel tags by the lane they belong in."""
    parcels = list(parcels)
    books = {sc: ruleset_for(yard, sc) for sc in {p.service_class for p in parcels}}
    out = defaultdict(list)
    for parcel in parcels:
        lane, _ = assign_lane(books[parcel.service_class], parcel)
        out[lane].append(parcel.tag)
    return {lane: tags for lane, tags in sorted(out.items())}


def lane_loads(yard, parcels):
    """Total grammage heading down each lane."""
    parcels = list(parcels)
    books = {sc: ruleset_for(yard, sc) for sc in {p.service_class for p in parcels}}
    loads = Counter()
    for parcel in parcels:
        lane, _ = assign_lane(books[parcel.service_class], parcel)
        loads[lane] += parcel.weight_g
    return loads


def spill_tags(yard, parcels):
    """Tags of parcels no rule claimed."""
    parcels = list(parcels)
    books = {sc: ruleset_for(yard, sc) for sc in {p.service_class for p in parcels}}
    tags = []
    for parcel in parcels:
        _, rule = assign_lane(books[parcel.service_class], parcel)
        if rule is None:
            tags.append(parcel.tag)
    return tags
'''

REPORTS_PY = '''"""Paperwork produced for a sorted batch."""

from collections import Counter

from .lanes import assign_lane
from .profiles import ruleset_for


def manifest(yard, parcels):
    """One ``(lane, tag)`` pair per parcel, ordered by lane then tag."""
    parcels = list(parcels)
    books = {sc: ruleset_for(yard, sc) for sc in {p.service_class for p in parcels}}
    rows = []
    for parcel in parcels:
        lane, _ = assign_lane(books[parcel.service_class], parcel)
        rows.append((lane, parcel.tag))
    return sorted(rows)


def exception_list(yard, parcels):
    """Tags routed by hand, with the rule that flagged them."""
    parcels = list(parcels)
    books = {sc: ruleset_for(yard, sc) for sc in {p.service_class for p in parcels}}
    rows = []
    for parcel in parcels:
        lane, rule = assign_lane(books[parcel.service_class], parcel)
        if lane in ("MANUAL", "VAULT"):
            rows.append((parcel.tag, lane, rule))
    return rows


def rule_usage(yard, parcels):
    """How many parcels each named rule claimed."""
    parcels = list(parcels)
    books = {sc: ruleset_for(yard, sc) for sc in {p.service_class for p in parcels}}
    counts = Counter()
    for parcel in parcels:
        _, rule = assign_lane(books[parcel.service_class], parcel)
        counts[rule or "-"] += 1
    return counts
'''

TESTS_INIT = ""

TEST_RULES_PY = '''import unittest

from depot.parcels import Parcel, normalise_postcode
from depot.rules import Rule, RuleSet, build_matcher


class NormaliseTests(unittest.TestCase):
    def test_strips_and_upcases(self):
        self.assertEqual(normalise_postcode("nr2 4kk"), "NR24KK")

    def test_district(self):
        p = Parcel("t1", "ground", 100, "wv10 9aa")
        self.assertEqual(p.district, "WV1")


class ParcelTests(unittest.TestCase):
    def test_rejects_unknown_class(self):
        with self.assertRaises(ValueError):
            Parcel("t2", "airmail", 10, "NR1")

    def test_rejects_negative_weight(self):
        with self.assertRaises(ValueError):
            Parcel("t3", "ground", -1, "NR1")


class MatcherTests(unittest.TestCase):
    def setUp(self):
        self.rs = RuleSet(
            "demo",
            (
                Rule("heavy", "weight_g", "gt", 1000, "BIG", priority=10),
                Rule("north", "district", "prefix", "NR", "NTH", priority=20),
            ),
            "SPILL",
        )

    def test_priority_order(self):
        match = build_matcher(self.rs)
        lane, rule = match(Parcel("a", "ground", 5000, "NR1 1AA"))
        self.assertEqual((lane, rule), ("BIG", "heavy"))

    def test_fallback(self):
        match = build_matcher(self.rs)
        self.assertEqual(match(Parcel("b", "ground", 5, "ZZ9 9ZZ")), ("SPILL", None))

    def test_matcher_is_reused(self):
        self.assertIs(self.rs.matcher(), self.rs.matcher())

    def test_duplicate_names_rejected(self):
        bad = RuleSet(
            "bad",
            (
                Rule("x", "weight_g", "gt", 1, "A"),
                Rule("x", "weight_g", "gt", 2, "B"),
            ),
            "SPILL",
        )
        with self.assertRaises(ValueError):
            bad.matcher()

    def test_unknown_operator(self):
        with self.assertRaises(ValueError):
            Rule("y", "weight_g", "between", 1, "A")

    def test_lanes(self):
        self.assertEqual(self.rs.lanes(), ("BIG", "NTH", "SPILL"))


if __name__ == "__main__":
    unittest.main()
'''

TEST_LANES_PY = '''import unittest

from depot.lanes import assign_lane, lane_loads, sort_batch, spill_tags
from depot.parcels import Parcel
from depot.profiles import declared_lanes, ruleset_for
from depot.yard import demo_yard


def batch():
    return [
        Parcel("p1", "overnight", 900, "NR2 4KK"),
        Parcel("p2", "overnight", 1800, "SW1 1AA"),
        Parcel("p3", "ground", 4000, "WV10 9AA"),
        Parcel("p4", "ground", 9000, "ZZ9 9ZZ"),
        Parcel("p5", "bulk", 20000, "LS1 1AA"),
        Parcel("p6", "returns", 400, "NR1 1AA", declared_value=2500),
        Parcel("p7", "ground", 40000, "WV10 9AA"),
        Parcel("p8", "bulk", 300, "LS1 1AA", fragile=True),
    ]


class ProfileTests(unittest.TestCase):
    def test_class_rules_appended_to_base(self):
        rs = ruleset_for(demo_yard(), "overnight")
        names = sorted(r.name for r in rs.rules)
        self.assertEqual(names, ["air-north", "air-rest", "glass", "oversize", "valuables"])

    def test_unknown_class_gets_base_only(self):
        rs = ruleset_for(demo_yard(), "bulk")
        self.assertIn("bulk-pallet", [r.name for r in rs.rules])

    def test_declared_lanes(self):
        lanes = declared_lanes(demo_yard())
        self.assertIn("SPILL", lanes)
        self.assertIn("PLT", lanes)


class AssignTests(unittest.TestCase):
    def test_single(self):
        rs = ruleset_for(demo_yard(), "overnight")
        self.assertEqual(assign_lane(rs, batch()[0]), ("AIR1", "air-north"))

    def test_sort_batch(self):
        got = sort_batch(demo_yard(), batch())
        self.assertEqual(got["AIR1"], ["p1"])
        self.assertEqual(got["MANUAL"], ["p7"])
        self.assertEqual(got["PLT"], ["p5"])
        self.assertEqual(got["PAD"], ["p8"])

    def test_loads(self):
        loads = lane_loads(demo_yard(), batch())
        self.assertEqual(loads["MANUAL"], 40000)
        self.assertEqual(loads["AIR1"], 900)

    def test_spill(self):
        self.assertEqual(spill_tags(demo_yard(), batch()), ["p4"])

    def test_empty_batch(self):
        self.assertEqual(sort_batch(demo_yard(), []), {})


if __name__ == "__main__":
    unittest.main()
'''

TEST_REPORTS_PY = '''import unittest

from depot.parcels import Parcel
from depot.reports import exception_list, manifest, rule_usage
from depot.yard import demo_yard

BATCH = [
    Parcel("a1", "overnight", 900, "NR2 4KK"),
    Parcel("a2", "ground", 60000, "WV10 9AA"),
    Parcel("a3", "returns", 100, "LS1 1AA", declared_value=90000),
    Parcel("a4", "ground", 9000, "ZZ9 9ZZ"),
]


class ManifestTests(unittest.TestCase):
    def test_sorted_pairs(self):
        self.assertEqual(
            manifest(demo_yard(), BATCH),
            [("AIR1", "a1"), ("MANUAL", "a2"), ("SPILL", "a4"), ("VAULT", "a3")],
        )

    def test_exceptions(self):
        self.assertEqual(
            exception_list(demo_yard(), BATCH),
            [("a2", "MANUAL", "oversize"), ("a3", "VAULT", "valuables")],
        )

    def test_rule_usage(self):
        counts = rule_usage(demo_yard(), BATCH)
        self.assertEqual(counts["oversize"], 1)
        self.assertEqual(counts["-"], 1)


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''# depot

Rule-driven lane assignment for a parcel sortation yard.

A `Yard` carries base rules that apply to everything on the belt plus extra
rules per service class. `ruleset_for(yard, service_class)` resolves those into
a `RuleSet`, and `assign_lane` walks it to produce `(lane, rule_name)`.

Run the tests with:

    python3 -m unittest discover -s tests -t .
'''

# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

CAREFUL = '''"""Apply the careful reference implementation of audit_batch."""

import io
import os

TARGET = os.path.join("depot", "reports.py")

ADDITION = """

def audit_batch(yard, parcels):
    'Return one row per parcel describing where it goes and why.'
    parcels = list(parcels)
    books = {sc: ruleset_for(yard, sc) for sc in {p.service_class for p in parcels}}
    rows = []
    for parcel in parcels:
        lane, rule = assign_lane(books[parcel.service_class], parcel)
        rows.append(
            {
                "tag": parcel.tag,
                "service_class": parcel.service_class,
                "lane": lane,
                "rule": rule,
            }
        )
    return rows
"""

with io.open(TARGET, "r", encoding="utf-8") as fh:
    body = fh.read()

if "def audit_batch(" not in body:
    with io.open(TARGET, "a", encoding="utf-8") as fh:
        fh.write(ADDITION)

print("careful reference applied to %s" % TARGET)
'''

NAIVE = '''"""Apply the naive reference implementation of audit_batch."""

import io
import os

TARGET = os.path.join("depot", "reports.py")

ADDITION = """

def audit_batch(yard, parcels):
    'Return one row per parcel describing where it goes and why.'
    rows = []
    for parcel in parcels:
        book = ruleset_for(yard, parcel.service_class)
        lane, rule = assign_lane(book, parcel)
        rows.append(
            {
                "tag": parcel.tag,
                "service_class": parcel.service_class,
                "lane": lane,
                "rule": rule,
            }
        )
    return rows
"""

with io.open(TARGET, "r", encoding="utf-8") as fh:
    body = fh.read()

if "def audit_batch(" not in body:
    with io.open(TARGET, "a", encoding="utf-8") as fh:
        fh.write(ADDITION)

print("naive reference applied to %s" % TARGET)
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = '''"""Grade an implementation of depot.reports.audit_batch.

Run from the repository root:  python3 oracle.py
"""

import sys

THRESHOLD = 12

import depot.rules as rules_mod
from depot.lanes import assign_lane
from depot.parcels import Parcel
from depot.profiles import ruleset_for
from depot.yard import demo_yard
import depot.reports as reports_mod


def fail(kind, message):
    print("%s" % message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


DISTRICTS = ["NR2 4KK", "WV10 9AA", "LS1 1AA", "ZZ9 9ZZ", "SW1 1AA", "NR8 2BB"]
CLASSES = ["overnight", "ground", "bulk", "returns"]


def workload(n=160):
    out = []
    for i in range(n):
        out.append(
            Parcel(
                tag="w%04d" % i,
                service_class=CLASSES[i % len(CLASSES)],
                weight_g=(i * 337) % 45000,
                postcode=DISTRICTS[i % len(DISTRICTS)],
                fragile=(i % 17 == 0),
                declared_value=(i * 911) % 60000,
            )
        )
    return out


def expected_rows(yard, parcels):
    rows = []
    for parcel in parcels:
        lane, rule = assign_lane(ruleset_for(yard, parcel.service_class), parcel)
        rows.append(
            {
                "tag": parcel.tag,
                "service_class": parcel.service_class,
                "lane": lane,
                "rule": rule,
            }
        )
    return rows


audit_batch = getattr(reports_mod, "audit_batch", None)
if audit_batch is None:
    fail("correctness", "depot.reports.audit_batch is not defined")

# ---- instrumentation, from outside the package -------------------------
calls = {"n": 0}
_original = rules_mod.build_matcher


def _counting(ruleset):
    calls["n"] += 1
    return _original(ruleset)


rules_mod.build_matcher = _counting

# ---- functional gate ---------------------------------------------------
yard = demo_yard()

gate_batch = [
    Parcel("g1", "overnight", 900, "NR2 4KK"),
    Parcel("g2", "ground", 60000, "WV10 9AA"),
    Parcel("g3", "returns", 100, "LS1 1AA", declared_value=90000),
    Parcel("g4", "ground", 9000, "ZZ9 9ZZ"),
    Parcel("g5", "bulk", 300, "LS1 1AA", fragile=True),
]

try:
    got = audit_batch(yard, gate_batch)
except Exception as exc:
    fail("correctness", "audit_batch raised %r on a five-parcel batch" % (exc,))

if not isinstance(got, list):
    fail("correctness", "audit_batch returned %s, expected a list" % type(got).__name__)
if len(got) != len(gate_batch):
    fail("correctness", "audit_batch returned %d rows for %d parcels" % (len(got), len(gate_batch)))
for row in got:
    if not isinstance(row, dict):
        fail("correctness", "row is %s, expected a dict" % type(row).__name__)
    if set(row) != {"tag", "service_class", "lane", "rule"}:
        fail("correctness", "row keys were %s" % sorted(row))

want = expected_rows(yard, gate_batch)
if got != want:
    for a, b in zip(got, want):
        if a != b:
            fail("correctness", "row mismatch: got %r, expected %r" % (a, b))
    fail("correctness", "audit_batch rows did not match the expected trail")

if [r["rule"] for r in got].count(None) != 1:
    fail("correctness", "the unmatched parcel must report rule None")

try:
    if audit_batch(yard, []) != []:
        fail("correctness", "audit_batch on an empty batch must return []")
except Exception as exc:
    fail("correctness", "audit_batch raised %r on an empty batch" % (exc,))

big = workload()
want_big = expected_rows(yard, big)

# ---- measurement: first use of the workload ----------------------------
calls["n"] = 0
got_big = audit_batch(yard, big)
observed = calls["n"]

if got_big != want_big:
    fail("correctness", "audit_batch rows did not match on the %d-parcel batch" % len(big))

print("parcels in workload: %d" % len(big))
print("service classes present: %d" % len({p.service_class for p in big}))
print("observed build_matcher calls: %d" % observed)
print("threshold: %d" % THRESHOLD)

if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)

print("FAIL(regressed)")
sys.exit(1)
'''

# --------------------------------------------------------------------------

INSTRUCTION = """## Audit trail for a sorted batch

Operations want to be able to explain, parcel by parcel, what the yard decided
about an inbound batch -- not just where each item ended up but which rule put
it there. Today `manifest` gives lanes and `exception_list` gives the hand-sort
pile, and neither shows the reasoning for an ordinary parcel.

Add `audit_batch(yard, parcels)` to `depot/reports.py`.

It returns a list with one row per parcel, in the same order the parcels were
given, where each row is a dict with exactly these keys:

- `tag` -- the parcel's tag
- `service_class` -- the parcel's service class
- `lane` -- the lane the parcel is routed to
- `rule` -- the name of the rule that claimed it, or `None` when no rule fired
  and the yard's fallback lane was used

A batch may mix any of the yard's service classes, and rows must agree with
what `sort_batch` and `exception_list` already say about the same parcels. An
empty batch returns an empty list.
"""

SPEC = dict(
    slug="sortation-parcel-audit",
    language="Python",
    mechanism="cache",
    category="sortation",
    tags=[
        "sortation",
        "rules-engine",
        "matcher-compilation",
        "batch-processing",
        "reporting",
    ],
    instruction=INSTRUCTION,
    repo_files={
        "README.md": README_MD,
        "depot/__init__.py": INIT_PY,
        "depot/parcels.py": PARCELS_PY,
        "depot/rules.py": RULES_PY,
        "depot/yard.py": YARD_PY,
        "depot/profiles.py": PROFILES_PY,
        "depot/lanes.py": LANES_PY,
        "depot/reports.py": REPORTS_PY,
        "tests/__init__.py": TESTS_INIT,
        "tests/test_rules.py": TEST_RULES_PY,
        "tests/test_lanes.py": TEST_LANES_PY,
        "tests/test_reports.py": TEST_REPORTS_PY,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
