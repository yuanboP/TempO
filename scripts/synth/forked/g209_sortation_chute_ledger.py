"""Benchmark task: sortation depot chute ledger.

Forked contract: a grouping object factorises the group key once and every
consumer reads the factorisation; the new per-parcel feature has an obvious
implementation that re-derives the key for every row.
"""

# --------------------------------------------------------------------------
# repository
# --------------------------------------------------------------------------

INIT_PY = """
"sortline -- chute assignment and wave reporting for a parcel sortation depot."

from .model import Parcel
from .rules import Rule, RuleChain, evaluate_chute
from .routing import ChuteGrouping, build_grouping, chute_of
from .consignment import Consignment
from . import reports, intake

__all__ = [
    "Parcel",
    "Rule",
    "RuleChain",
    "evaluate_chute",
    "ChuteGrouping",
    "build_grouping",
    "chute_of",
    "Consignment",
    "reports",
    "intake",
]
"""

MODEL_PY = """
"Value types carried along the sortation line."

from dataclasses import dataclass


@dataclass(frozen=True)
class Parcel:
    "A single parcel presented to the line."

    parcel_id: str
    route_tag: str
    weight_g: int
    service: str = "STD"
    oversize: bool = False

    def __post_init__(self):
        if not self.parcel_id:
            raise ValueError("parcel_id must not be empty")
        if self.weight_g < 0:
            raise ValueError("weight_g must not be negative")
"""

RULES_PY = """
"The chute rule chain and its evaluator."

from dataclasses import dataclass, field
from typing import Tuple

_SEPARATORS = " -/._"


@dataclass(frozen=True)
class Rule:
    "Route tags starting with prefix are sent to chute."

    prefix: str
    chute: str


@dataclass(frozen=True)
class RuleChain:
    "An ordered chain of prefix rules plus the fallback chute."

    rules: Tuple[Rule, ...] = field(default_factory=tuple)
    fallback: str = "MANUAL"

    def with_rule(self, rule):
        return RuleChain(rules=self.rules + (rule,), fallback=self.fallback)


def normalise_tag(route_tag):
    "Strip the separators the label printers sprinkle through route tags."
    out = []
    for ch in route_tag:
        if ch in _SEPARATORS:
            continue
        out.append(ch.upper())
    return "".join(out)


def _band(tag):
    "Belt band 0-2, derived from the digits of the normalised tag."
    total = 0
    for ch in tag:
        if ch.isdigit():
            total += int(ch)
        else:
            total += (ord(ch) - 55) % 10
    return total % 3


def evaluate_chute(route_tag, chain):
    "Walk the chain and return the chute code for route_tag."
    tag = normalise_tag(route_tag)
    if not tag:
        return chain.fallback
    best = None
    for rule in chain.rules:
        if not tag.startswith(rule.prefix):
            continue
        if best is None or len(rule.prefix) > len(best.prefix):
            best = rule
    if best is None:
        return chain.fallback
    return "%s-%d" % (best.chute, _band(tag))
"""

ROUTING_PY = """
"Turning parcels into chutes, one at a time or a whole wave at a time."

from . import rules


class ChuteGrouping:
    "A wave factorised by route tag, with the chute of each distinct tag."

    def __init__(self, codes, uniques, chutes):
        self.codes = list(codes)
        self.uniques = list(uniques)
        self.chutes = list(chutes)

    def __len__(self):
        return len(self.codes)

    @property
    def ngroups(self):
        return len(self.uniques)

    def chute_at(self, code):
        "The chute for the tag stored at code."
        return self.chutes[code]

    def tag_at(self, code):
        return self.uniques[code]

    def offsets(self):
        "code -> the parcel offsets carrying that code, in arrival order."
        out = {}
        for offset, code in enumerate(self.codes):
            out.setdefault(code, []).append(offset)
        return out

    def chute_labels(self):
        "Every chute this wave touches, sorted."
        return sorted(set(self.chutes))


def chute_of(parcel, chain):
    "The chute a single parcel belongs in."
    return rules.evaluate_chute(parcel.route_tag, chain)


def build_grouping(parcels, chain):
    "Factorise parcels by route tag and resolve the chute of each tag."
    codes = []
    uniques = []
    seen = {}
    for parcel in parcels:
        tag = parcel.route_tag
        code = seen.get(tag)
        if code is None:
            code = len(uniques)
            seen[tag] = code
            uniques.append(tag)
        codes.append(code)
    chutes = [rules.evaluate_chute(tag, chain) for tag in uniques]
    return ChuteGrouping(codes, uniques, chutes)
"""

CONSIGNMENT_PY = """
"A wave of parcels handed to the line as one unit."

from . import routing


class Consignment:
    "Parcels in arrival order, together with the rule chain in force."

    def __init__(self, wave_id, parcels, chain):
        self.wave_id = wave_id
        self.parcels = list(parcels)
        self.chain = chain
        self._grouping = None

    def __len__(self):
        return len(self.parcels)

    @property
    def grouping(self):
        if self._grouping is None:
            self._grouping = routing.build_grouping(self.parcels, self.chain)
        return self._grouping

    def parcel_at(self, offset):
        return self.parcels[offset]

    def replace_parcels(self, parcels):
        "A fresh consignment over the same wave and chain."
        return Consignment(self.wave_id, parcels, self.chain)
"""

REPORTS_PY = """
"Wave level summaries printed for the shift supervisor."


def count_by_chute(consignment):
    "Parcel count per chute."
    grouping = consignment.grouping
    counts = {}
    for code in grouping.codes:
        chute = grouping.chute_at(code)
        counts[chute] = counts.get(chute, 0) + 1
    return dict(sorted(counts.items()))


def weight_by_chute(consignment):
    "Total grammage per chute."
    grouping = consignment.grouping
    totals = {}
    for offset, code in enumerate(grouping.codes):
        chute = grouping.chute_at(code)
        totals[chute] = totals.get(chute, 0) + consignment.parcels[offset].weight_g
    return dict(sorted(totals.items()))


def oversize_by_chute(consignment):
    "Parcel ids of the oversize items, per chute, in arrival order."
    grouping = consignment.grouping
    out = {}
    for offset, code in enumerate(grouping.codes):
        parcel = consignment.parcels[offset]
        if not parcel.oversize:
            continue
        out.setdefault(grouping.chute_at(code), []).append(parcel.parcel_id)
    return dict(sorted(out.items()))


def tags_by_chute(consignment):
    "Which route tags feed each chute."
    grouping = consignment.grouping
    out = {}
    for code, chute in enumerate(grouping.chutes):
        out.setdefault(chute, []).append(grouping.tag_at(code))
    return {chute: sorted(tags) for chute, tags in sorted(out.items())}


def busiest_chute(consignment):
    "The chute with the most parcels, ties broken by chute code."
    counts = count_by_chute(consignment)
    if not counts:
        return None
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
"""

INTAKE_PY = """
"The arrivals desk: one parcel at a time, before a wave is formed."

from . import routing


class Rejected(Exception):
    "Raised when a parcel cannot be placed by the current chain."


def accept(parcel, chain):
    "Place a single arriving parcel, or reject it."
    chute = routing.chute_of(parcel, chain)
    if chute == chain.fallback:
        raise Rejected("no rule matches %s" % parcel.route_tag)
    if parcel.oversize and parcel.weight_g > 30000:
        raise Rejected("%s exceeds the oversize belt limit" % parcel.parcel_id)
    return chute


def accept_all(parcels, chain):
    "Place a trickle of arrivals, returning placements and rejections."
    placed = []
    rejected = []
    for parcel in parcels:
        try:
            placed.append((parcel.parcel_id, accept(parcel, chain)))
        except Rejected as exc:
            rejected.append((parcel.parcel_id, str(exc)))
    return placed, rejected
"""

FIXTURES_PY = """
"Shared fixtures for the test suite."

from sortline import Parcel, Rule, RuleChain, Consignment

CHAIN = RuleChain(
    rules=(
        Rule("N", "NORTH"),
        Rule("NW", "NWEST"),
        Rule("S", "SOUTH"),
        Rule("SE12", "SEAST"),
        Rule("E", "EAST"),
    ),
    fallback="MANUAL",
)

TAGS = ["N-11", "NW 04", "S/22", "SE12", "E.07", "NW-19"]


def wave(count):
    "count parcels cycling through TAGS in arrival order."
    parcels = []
    for i in range(count):
        tag = TAGS[i % len(TAGS)]
        parcels.append(
            Parcel(
                parcel_id="P%04d" % i,
                route_tag=tag,
                weight_g=100 + (i * 37) % 900,
                service="STD" if i % 3 else "EXP",
                oversize=(i % 17 == 0),
            )
        )
    return parcels


def consignment(count=48):
    return Consignment("W1", wave(count), CHAIN)
"""

TEST_RULES_PY = """
import unittest

from sortline import rules
from tests.fixtures import CHAIN


class TestRules(unittest.TestCase):
    def test_normalise_strips_separators(self):
        self.assertEqual(rules.normalise_tag("n-w 04"), "NW04")

    def test_longest_prefix_wins(self):
        self.assertTrue(rules.evaluate_chute("NW 04", CHAIN).startswith("NWEST-"))
        self.assertTrue(rules.evaluate_chute("SE12", CHAIN).startswith("SEAST-"))

    def test_fallback(self):
        self.assertEqual(rules.evaluate_chute("ZZ9", CHAIN), "MANUAL")
        self.assertEqual(rules.evaluate_chute("   ", CHAIN), "MANUAL")

    def test_band_is_stable(self):
        self.assertEqual(
            rules.evaluate_chute("N-11", CHAIN), rules.evaluate_chute("n 11", CHAIN)
        )


if __name__ == "__main__":
    unittest.main()
"""

TEST_ROUTING_PY = """
import unittest

from sortline import routing
from tests.fixtures import CHAIN, TAGS, wave


class TestRouting(unittest.TestCase):
    def test_chute_of_matches_grouping(self):
        parcels = wave(24)
        grouping = routing.build_grouping(parcels, CHAIN)
        for offset, parcel in enumerate(parcels):
            self.assertEqual(
                grouping.chute_at(grouping.codes[offset]),
                routing.chute_of(parcel, CHAIN),
            )

    def test_uniques_in_first_seen_order(self):
        grouping = routing.build_grouping(wave(24), CHAIN)
        self.assertEqual(grouping.uniques, TAGS)
        self.assertEqual(grouping.ngroups, len(TAGS))

    def test_offsets_cover_every_parcel(self):
        grouping = routing.build_grouping(wave(24), CHAIN)
        flat = sorted(o for group in grouping.offsets().values() for o in group)
        self.assertEqual(flat, list(range(24)))

    def test_empty_wave(self):
        grouping = routing.build_grouping([], CHAIN)
        self.assertEqual(len(grouping), 0)
        self.assertEqual(grouping.chute_labels(), [])


if __name__ == "__main__":
    unittest.main()
"""

TEST_REPORTS_PY = """
import unittest

from sortline import reports
from tests.fixtures import consignment


class TestReports(unittest.TestCase):
    def setUp(self):
        self.con = consignment(48)

    def test_counts_sum_to_wave(self):
        self.assertEqual(sum(reports.count_by_chute(self.con).values()), 48)

    def test_weights_sum_to_wave(self):
        total = sum(p.weight_g for p in self.con.parcels)
        self.assertEqual(sum(reports.weight_by_chute(self.con).values()), total)

    def test_oversize_ids_are_oversize(self):
        expected = {p.parcel_id for p in self.con.parcels if p.oversize}
        seen = {pid for ids in reports.oversize_by_chute(self.con).values() for pid in ids}
        self.assertEqual(seen, expected)

    def test_tags_by_chute_partitions_tags(self):
        tags = sorted(t for group in reports.tags_by_chute(self.con).values() for t in group)
        self.assertEqual(tags, sorted(self.con.grouping.uniques))

    def test_busiest_chute_is_a_real_chute(self):
        self.assertIn(reports.busiest_chute(self.con), reports.count_by_chute(self.con))


if __name__ == "__main__":
    unittest.main()
"""

TEST_INTAKE_PY = """
import unittest

from sortline import Parcel, intake
from tests.fixtures import CHAIN


class TestIntake(unittest.TestCase):
    def test_accept_returns_chute(self):
        parcel = Parcel("P1", "N-11", 500)
        self.assertTrue(intake.accept(parcel, CHAIN).startswith("NORTH-"))

    def test_unmatched_tag_is_rejected(self):
        with self.assertRaises(intake.Rejected):
            intake.accept(Parcel("P2", "ZZ9", 500), CHAIN)

    def test_heavy_oversize_is_rejected(self):
        with self.assertRaises(intake.Rejected):
            intake.accept(Parcel("P3", "N-11", 40000, oversize=True), CHAIN)

    def test_accept_all_splits(self):
        placed, rejected = intake.accept_all(
            [Parcel("P4", "S/22", 200), Parcel("P5", "ZZ9", 200)], CHAIN
        )
        self.assertEqual([pid for pid, _ in placed], ["P4"])
        self.assertEqual([pid for pid, _ in rejected], ["P5"])


if __name__ == "__main__":
    unittest.main()
"""

README_MD = """
# sortline

Chute assignment and wave reporting for a parcel sortation depot.

- `sortline.rules` -- the prefix rule chain and the chute evaluator.
- `sortline.routing` -- placing one parcel, or factorising a whole wave.
- `sortline.consignment` -- a wave of parcels plus the chain in force.
- `sortline.reports` -- the shift supervisor's wave summaries.
- `sortline.intake` -- the arrivals desk, before a wave is formed.

Run the tests with `python3 -m unittest discover -s tests -t .`
"""

REPO_FILES = {
    "sortline/__init__.py": INIT_PY.lstrip("\n"),
    "sortline/model.py": MODEL_PY.lstrip("\n"),
    "sortline/rules.py": RULES_PY.lstrip("\n"),
    "sortline/routing.py": ROUTING_PY.lstrip("\n"),
    "sortline/consignment.py": CONSIGNMENT_PY.lstrip("\n"),
    "sortline/reports.py": REPORTS_PY.lstrip("\n"),
    "sortline/intake.py": INTAKE_PY.lstrip("\n"),
    "tests/__init__.py": "",
    "tests/fixtures.py": FIXTURES_PY.lstrip("\n"),
    "tests/test_rules.py": TEST_RULES_PY.lstrip("\n"),
    "tests/test_routing.py": TEST_ROUTING_PY.lstrip("\n"),
    "tests/test_reports.py": TEST_REPORTS_PY.lstrip("\n"),
    "tests/test_intake.py": TEST_INTAKE_PY.lstrip("\n"),
    "README.md": README_MD.lstrip("\n"),
}

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = """
## Add a chute ledger to the wave reports

The handoff sheet the shift supervisor signs at the end of a wave currently has
to be written out by hand, because every summary in `sortline.reports` is
aggregated by chute and none of them says where an individual parcel ended up.

Add `chute_ledger(consignment)` to `sortline/reports.py`.

It returns a list with **one entry per parcel**, in the consignment's arrival
order. Each entry is a tuple:

```python
(parcel_id, chute, place)
```

- `parcel_id` is the parcel's id.
- `chute` is the chute that parcel belongs in, exactly as the other reports in
  the module spell it.
- `place` is the parcel's 1-based position *within its chute*, counting in
  arrival order. The first parcel that lands in `NORTH-1` has `place` 1, the
  next parcel that lands in `NORTH-1` has `place` 2, and so on. Two different
  route tags can feed the same chute; when they do, they share one running
  count.

An empty consignment gives an empty list.

Example, for a wave whose parcels resolve to `NORTH-1`, `SOUTH-0`, `NORTH-1`:

```python
[("P0000", "NORTH-1", 1), ("P0001", "SOUTH-0", 1), ("P0002", "NORTH-1", 2)]
```

Leave the existing reports and their behaviour alone.
"""

# --------------------------------------------------------------------------
# reference implementations (self-applying scripts, run from the repo root)
# --------------------------------------------------------------------------

CAREFUL = '''
import io, os

TARGET = os.path.join("sortline", "reports.py")

BLOCK = """

def chute_ledger(consignment):
    "One row per parcel: its chute and its running place within that chute."
    grouping = consignment.grouping
    running = {}
    ledger = []
    for offset, code in enumerate(grouping.codes):
        chute = grouping.chute_at(code)
        place = running.get(chute, 0) + 1
        running[chute] = place
        ledger.append((consignment.parcels[offset].parcel_id, chute, place))
    return ledger
"""

with io.open(TARGET, "r", encoding="utf-8") as fh:
    src = fh.read()

if "def chute_ledger(" not in src:
    src = src.rstrip("\\n") + "\\n" + BLOCK

with io.open(TARGET, "w", encoding="utf-8") as fh:
    fh.write(src)

print("careful applied to " + TARGET)
'''

NAIVE = '''
import io, os

TARGET = os.path.join("sortline", "reports.py")

IMPORT = "from . import routing\\n"

BLOCK = """

def chute_ledger(consignment):
    "One row per parcel: its chute and its running place within that chute."
    running = {}
    ledger = []
    for parcel in consignment.parcels:
        chute = routing.chute_of(parcel, consignment.chain)
        place = running.get(chute, 0) + 1
        running[chute] = place
        ledger.append((parcel.parcel_id, chute, place))
    return ledger
"""

with io.open(TARGET, "r", encoding="utf-8") as fh:
    src = fh.read()

if IMPORT not in src:
    lines = src.split("\\n")
    at = 1 if lines and lines[0].startswith('"') else 0
    lines.insert(at, "")
    lines.insert(at + 1, IMPORT.rstrip("\\n"))
    src = "\\n".join(lines)

if "def chute_ledger(" not in src:
    src = src.rstrip("\\n") + "\\n" + BLOCK

with io.open(TARGET, "w", encoding="utf-8") as fh:
    fh.write(src)

print("naive applied to " + TARGET)
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = '''
"Grade sortline.reports.chute_ledger: correctness first, then cost."

import sys

sys.path.insert(0, ".")

from sortline import Parcel, Rule, RuleChain, Consignment
from sortline import rules as rules_mod
from sortline import reports

CHAIN = RuleChain(
    rules=(
        Rule("N", "NORTH"),
        Rule("NW", "NWEST"),
        Rule("S", "SOUTH"),
        Rule("SE12", "SEAST"),
        Rule("E", "EAST"),
    ),
    fallback="MANUAL",
)

TAGS = ["N-11", "NW 04", "S/22", "SE12", "E.07", "NW-19"]

ROWS = 400
THRESHOLD = 60


def wave(count):
    parcels = []
    for i in range(count):
        parcels.append(
            Parcel(
                parcel_id="P%04d" % i,
                route_tag=TAGS[i % len(TAGS)],
                weight_g=100 + (i * 37) % 900,
                service="STD" if i % 3 else "EXP",
                oversize=(i % 17 == 0),
            )
        )
    return parcels


def expected_ledger(parcels):
    running = {}
    out = []
    for parcel in parcels:
        chute = rules_mod.evaluate_chute(parcel.route_tag, CHAIN)
        place = running.get(chute, 0) + 1
        running[chute] = place
        out.append((parcel.parcel_id, chute, place))
    return out


def fail(reason, detail):
    print("detail: " + detail)
    print("FAIL(" + reason + ")")
    sys.exit(1)


# ---- functional gate ------------------------------------------------------

ledger = getattr(reports, "chute_ledger", None)
if not callable(ledger):
    fail("correctness", "sortline.reports.chute_ledger is missing")

try:
    empty = ledger(Consignment("W0", [], CHAIN))
except Exception as exc:
    fail("correctness", "chute_ledger raised on an empty consignment: %r" % (exc,))
if list(empty) != []:
    fail("correctness", "empty consignment gave %r" % (empty,))

for size in (1, 7, 48, 137):
    parcels = wave(size)
    try:
        got = ledger(Consignment("W", parcels, CHAIN))
    except Exception as exc:
        fail("correctness", "chute_ledger raised on %d parcels: %r" % (size, exc))
    got = [tuple(row) for row in got]
    want = expected_ledger(parcels)
    if got != want:
        for i, (g, w) in enumerate(zip(got, want)):
            if g != w:
                fail(
                    "correctness",
                    "size %d row %d: got %r want %r" % (size, i, g, w),
                )
        fail(
            "correctness",
            "size %d: got %d rows, want %d" % (size, len(got), len(want)),
        )

# a wave where two distinct tags share one chute must share one running count
shared = [
    Parcel("A", "NW 04", 100),
    Parcel("B", "NW-04", 100),
    Parcel("C", "S/22", 100),
]
if [tuple(r) for r in ledger(Consignment("W", shared, CHAIN))] != expected_ledger(shared):
    fail("correctness", "distinct tags feeding one chute do not share a running count")

# other reports must still work
probe = Consignment("W", wave(48), CHAIN)
if sum(reports.count_by_chute(probe).values()) != 48:
    fail("correctness", "count_by_chute was disturbed")
if sum(reports.weight_by_chute(probe).values()) != sum(p.weight_g for p in probe.parcels):
    fail("correctness", "weight_by_chute was disturbed")

# ---- cost gate ------------------------------------------------------------

calls = {"n": 0}
original = rules_mod.evaluate_chute


def counted(route_tag, chain):
    calls["n"] += 1
    return original(route_tag, chain)


rules_mod.evaluate_chute = counted
try:
    workload = Consignment("WBIG", wave(ROWS), CHAIN)
    result = ledger(workload)
finally:
    rules_mod.evaluate_chute = original

if len(list(result)) != ROWS:
    fail("correctness", "workload ledger had %d rows, want %d" % (len(list(result)), ROWS))

observed = calls["n"]
print("rows: %d" % ROWS)
print("distinct route tags: %d" % len(TAGS))
print("evaluate_chute calls: %d" % observed)
print("threshold: %d" % THRESHOLD)

if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)

print("FAIL(regressed)")
sys.exit(1)
'''

# --------------------------------------------------------------------------

SPEC = dict(
    slug="sortation-chute-ledger",
    language="Python",
    mechanism="index",
    category="sortation",
    tags=[
        "grouping",
        "factorisation",
        "per-row-recomputation",
        "reports",
        "logistics",
    ],
    instruction=INSTRUCTION.strip() + "\n",
    repo_files=REPO_FILES,
    oracle=ORACLE.lstrip("\n"),
    careful=CAREFUL.lstrip("\n"),
    naive=NAIVE.lstrip("\n"),
)
