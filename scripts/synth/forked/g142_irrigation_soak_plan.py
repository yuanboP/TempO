"""Benchmark task: verdigris irrigation controller -- soak plan feature."""

MODEL_PY = '''"""Value objects for the emitter network."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Emitter:
    """A single dripper hanging off a manifold."""

    tag: str
    zone: str
    nominal_lpm: float
    elevation_m: float = 0.0
    aliases: tuple = ()


@dataclass(frozen=True)
class Resolved:
    """An emitter together with what it actually delivers on its manifold."""

    emitter: Emitter
    effective_lpm: float


@dataclass
class Manifold:
    """A pressurised run feeding a set of emitters."""

    name: str
    inlet_kpa: float
    emitters: list = field(default_factory=list)

    def add(self, emitter):
        self.emitters.append(emitter)
        return emitter
'''

PRESSURE_PY = '''"""Hydraulic maths for a manifold."""

GRAVITY_KPA_PER_M = 9.81
SHARE_PENALTY = 0.25


def compensation_curve(manifold):
    """Delivery factor per emitter tag at the manifold inlet pressure."""
    head = float(manifold.inlet_kpa)
    if head <= 0.0:
        raise ValueError("manifold %s has no inlet pressure" % manifold.name)
    total = sum(e.nominal_lpm for e in manifold.emitters) or 1.0
    curve = {}
    for emitter in manifold.emitters:
        drop = emitter.elevation_m * GRAVITY_KPA_PER_M
        share = emitter.nominal_lpm / total
        factor = (head - drop) / head * (1.0 - SHARE_PENALTY * share)
        curve[emitter.tag] = round(max(factor, 0.05), 6)
    return curve


def litres(effective_lpm, minutes):
    """Water delivered by an emitter running for `minutes`."""
    return round(effective_lpm * minutes, 3)
'''

TOPOLOGY_PY = '''"""Naming and resolution over a manifold."""

from . import pressure
from .model import Resolved


def canonical_tag(tag):
    """Fold a handset-written tag onto its canonical spelling."""
    return "".join(ch for ch in str(tag).upper() if ch.isalnum())


def build_lookup(manifold):
    """Resolved records for `manifold`, keyed by canonical tag and alias."""
    curve = pressure.compensation_curve(manifold)
    table = {}
    for emitter in manifold.emitters:
        record = Resolved(
            emitter=emitter,
            effective_lpm=round(emitter.nominal_lpm * curve[emitter.tag], 4),
        )
        for name in (emitter.tag,) + tuple(emitter.aliases):
            table[canonical_tag(name)] = record
    return table


def distinct(lookup):
    """The records in `lookup`, one per emitter, in manifold order."""
    seen = set()
    out = []
    for record in lookup.values():
        if record.emitter.tag in seen:
            continue
        seen.add(record.emitter.tag)
        out.append(record)
    return out


def zones_of(manifold):
    """Sorted zone labels present on `manifold`."""
    return sorted({e.zone for e in manifold.emitters})
'''

QUERIES_PY = '''"""Single-shot questions asked of a manifold."""

from . import topology


def emitter_for(manifold, tag):
    """The resolved emitter answering to `tag`, or None."""
    return topology.build_lookup(manifold).get(topology.canonical_tag(tag))


def zone_for(manifold, tag):
    """The zone `tag` belongs to, or None."""
    record = emitter_for(manifold, tag)
    return None if record is None else record.emitter.zone


def delivery_of(manifold, tag):
    """Litres per minute actually reaching `tag`, or None."""
    record = emitter_for(manifold, tag)
    return None if record is None else record.effective_lpm
'''

SCHEDULE_PY = '''"""Watering programmes built from a manifold."""

from . import pressure
from . import topology


def nightly_cycle(manifold, minutes_by_zone):
    """Rows for the overnight run, one per emitter with a zone budget."""
    lookup = topology.build_lookup(manifold)
    rows = []
    for record in topology.distinct(lookup):
        minutes = minutes_by_zone.get(record.emitter.zone)
        if not minutes:
            continue
        rows.append({
            "tag": record.emitter.tag,
            "zone": record.emitter.zone,
            "minutes": minutes,
            "litres": pressure.litres(record.effective_lpm, minutes),
        })
    rows.sort(key=lambda row: (row["zone"], row["tag"]))
    return rows


def rezone_plan(manifold, moves):
    """Apply `moves` -- (tag, new zone) pairs -- and describe the result."""
    lookup = topology.build_lookup(manifold)
    applied = []
    rejected = []
    for tag, new_zone in moves:
        record = lookup.get(topology.canonical_tag(tag))
        if record is None:
            rejected.append(tag)
            continue
        applied.append({
            "tag": record.emitter.tag,
            "from": record.emitter.zone,
            "to": new_zone,
        })
    return {"applied": applied, "rejected": rejected}


def budget_for_zone(manifold, zone, minutes):
    """Total litres the named zone draws over `minutes`."""
    lookup = topology.build_lookup(manifold)
    total = 0.0
    for record in topology.distinct(lookup):
        if record.emitter.zone == zone:
            total += pressure.litres(record.effective_lpm, minutes)
    return round(total, 3)
'''

REPORT_PY = '''"""Human-readable summaries."""

from . import topology


def manifold_summary(manifold):
    """Per-zone emitter counts and delivery totals."""
    lookup = topology.build_lookup(manifold)
    buckets = {}
    for record in topology.distinct(lookup):
        bucket = buckets.setdefault(
            record.emitter.zone, {"zone": record.emitter.zone, "emitters": 0, "lpm": 0.0}
        )
        bucket["emitters"] += 1
        bucket["lpm"] = round(bucket["lpm"] + record.effective_lpm, 4)
    return [buckets[zone] for zone in sorted(buckets)]


def weakest_emitters(manifold, count=3):
    """The `count` emitters delivering least, weakest first."""
    lookup = topology.build_lookup(manifold)
    ranked = sorted(topology.distinct(lookup), key=lambda r: (r.effective_lpm, r.emitter.tag))
    return [r.emitter.tag for r in ranked[:count]]
'''

INIT_PY = '''"""verdigris -- a greenhouse irrigation controller."""

from .model import Emitter, Manifold, Resolved

__all__ = ["Emitter", "Manifold", "Resolved"]
'''

TESTS_PY = '''import unittest

from verdigris import Emitter, Manifold
from verdigris import pressure, queries, report, schedule, topology


def sample():
    bed = Manifold(name="north-bed", inlet_kpa=240.0)
    bed.add(Emitter("B01", "rose", 1.5, 0.0, aliases=("west-head",)))
    bed.add(Emitter("B02", "rose", 2.0, 0.8))
    bed.add(Emitter("B03", "fern", 1.0, 1.6, aliases=("shade-1", "s1")))
    bed.add(Emitter("B04", "fern", 2.5, 0.4))
    return bed


class TopologyTests(unittest.TestCase):
    def test_canonical_tag_folds_punctuation_and_case(self):
        self.assertEqual(topology.canonical_tag(" b-01 "), "B01")
        self.assertEqual(topology.canonical_tag("West Head"), "WESTHEAD")

    def test_lookup_covers_aliases(self):
        lookup = topology.build_lookup(sample())
        self.assertIn("S1", lookup)
        self.assertEqual(lookup["S1"].emitter.tag, "B03")
        self.assertEqual(lookup["WESTHEAD"].emitter.tag, "B01")

    def test_distinct_is_one_record_per_emitter(self):
        lookup = topology.build_lookup(sample())
        self.assertEqual([r.emitter.tag for r in topology.distinct(lookup)],
                         ["B01", "B02", "B03", "B04"])

    def test_zones(self):
        self.assertEqual(topology.zones_of(sample()), ["fern", "rose"])


class PressureTests(unittest.TestCase):
    def test_elevation_reduces_factor(self):
        curve = pressure.compensation_curve(sample())
        self.assertLess(curve["B03"], curve["B01"])

    def test_zero_inlet_is_rejected(self):
        bad = Manifold(name="dry", inlet_kpa=0.0)
        with self.assertRaises(ValueError):
            pressure.compensation_curve(bad)

    def test_litres_rounds(self):
        self.assertEqual(pressure.litres(1.23456, 10), 12.346)


class QueryTests(unittest.TestCase):
    def test_zone_for_alias(self):
        self.assertEqual(queries.zone_for(sample(), "shade-1"), "fern")

    def test_unknown_tag(self):
        self.assertIsNone(queries.emitter_for(sample(), "nope"))
        self.assertIsNone(queries.delivery_of(sample(), "nope"))


class ScheduleTests(unittest.TestCase):
    def test_nightly_cycle_skips_unbudgeted_zones(self):
        rows = schedule.nightly_cycle(sample(), {"rose": 10})
        self.assertEqual([r["tag"] for r in rows], ["B01", "B02"])
        self.assertTrue(all(r["litres"] > 0 for r in rows))

    def test_rezone_plan_reports_rejects(self):
        out = schedule.rezone_plan(sample(), [("s1", "rose"), ("zz", "rose")])
        self.assertEqual(out["applied"], [{"tag": "B03", "from": "fern", "to": "rose"}])
        self.assertEqual(out["rejected"], ["zz"])

    def test_budget_for_zone(self):
        self.assertGreater(schedule.budget_for_zone(sample(), "fern", 10), 0.0)


class ReportTests(unittest.TestCase):
    def test_summary_groups_by_zone(self):
        rows = report.manifold_summary(sample())
        self.assertEqual([r["zone"] for r in rows], ["fern", "rose"])
        self.assertEqual([r["emitters"] for r in rows], [2, 2])

    def test_weakest(self):
        self.assertEqual(len(report.weakest_emitters(sample(), 2)), 2)


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = '''## Soak plan

Field staff walk the greenhouse with a handset and punch in one-off soaks:
"give B12 twelve minutes, give the shade head six". Right now those go on a
clipboard. Give `verdigris/schedule.py` a `soak_plan(manifold, requests)` so the
controller can take them directly.

`requests` is a sequence of `(tag, minutes)` pairs.

Tags come off a handset, so they are written loosely -- `" b-12 "`, `"B12"` and
`"b12"` all name the same emitter -- and staff often type an emitter's alias
instead of its tag.

Return a dict with two keys:

- `"rows"` -- one entry per request that names a real emitter, in the order the
  requests were given. Each entry is a dict with:
  - `"tag"`: the emitter's own tag, not whatever the request wrote
  - `"zone"`: the emitter's zone
  - `"minutes"`: the minutes asked for
  - `"litres"`: what that emitter puts out over those minutes at the manifold's
    inlet pressure, from `pressure.litres`
- `"unresolved"` -- the request tags that name no emitter, spelled exactly as
  they were written, in the order they were given

Two requests naming the same emitter each get their own row.
'''

CAREFUL = r'''import io

PATH = "verdigris/schedule.py"

BLOCK = """

def soak_plan(manifold, requests):
    lookup = topology.build_lookup(manifold)
    rows = []
    unresolved = []
    for tag, minutes in requests:
        record = lookup.get(topology.canonical_tag(tag))
        if record is None:
            unresolved.append(tag)
            continue
        rows.append({
            "tag": record.emitter.tag,
            "zone": record.emitter.zone,
            "minutes": minutes,
            "litres": pressure.litres(record.effective_lpm, minutes),
        })
    return {"rows": rows, "unresolved": unresolved}
"""

with io.open(PATH, "r", encoding="utf-8") as fh:
    src = fh.read()
with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.write(src.rstrip("\n") + "\n" + BLOCK)
print("applied careful")
'''

NAIVE = r'''import io

PATH = "verdigris/schedule.py"

BLOCK = """

def soak_plan(manifold, requests):
    rows = []
    unresolved = []
    for tag, minutes in requests:
        record = queries.emitter_for(manifold, tag)
        if record is None:
            unresolved.append(tag)
            continue
        rows.append({
            "tag": record.emitter.tag,
            "zone": record.emitter.zone,
            "minutes": minutes,
            "litres": pressure.litres(record.effective_lpm, minutes),
        })
    return {"rows": rows, "unresolved": unresolved}
"""

with io.open(PATH, "r", encoding="utf-8") as fh:
    src = fh.read()
src = src.replace("from . import topology\n", "from . import queries\nfrom . import topology\n", 1)
with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.write(src.rstrip("\n") + "\n" + BLOCK)
print("applied naive")
'''

ORACLE = r'''import sys

sys.path.insert(0, ".")

THRESHOLD = 3


def verdict(kind, note=""):
    if note:
        print(note)
    print("%s(%s)" % ("PASS" if kind == "efficient" else "FAIL", kind))
    sys.exit(0 if kind == "efficient" else 1)


try:
    from verdigris import Emitter, Manifold
    from verdigris import pressure, schedule, topology
except Exception as exc:
    verdict("correctness", "import failed: %r" % (exc,))


def manifold(n):
    bed = Manifold(name="bench", inlet_kpa=240.0)
    for i in range(n):
        bed.add(Emitter(
            tag="B%03d" % i,
            zone="zone-%d" % (i % 5),
            nominal_lpm=1.0 + (i % 7) * 0.5,
            elevation_m=(i % 6) * 0.35,
            aliases=("head-%d" % i,),
        ))
    return bed


def expected(bed, requests):
    lookup = topology.build_lookup(bed)
    rows = []
    unresolved = []
    for tag, minutes in requests:
        record = lookup.get(topology.canonical_tag(tag))
        if record is None:
            unresolved.append(tag)
            continue
        rows.append({
            "tag": record.emitter.tag,
            "zone": record.emitter.zone,
            "minutes": minutes,
            "litres": pressure.litres(record.effective_lpm, minutes),
        })
    return {"rows": rows, "unresolved": unresolved}


if not hasattr(schedule, "soak_plan"):
    verdict("correctness", "schedule.soak_plan is missing")

small = manifold(8)
cases = [
    [(" b-002 ", 10), ("HEAD-4", 5), ("nope", 3), ("B002", 7), ("b005", 0)],
    [("head-7", 12)],
    [("qq", 1), ("  ", 2)],
    [],
]
for requests in cases:
    try:
        got = schedule.soak_plan(small, list(requests))
    except Exception as exc:
        verdict("correctness", "soak_plan raised on %r: %r" % (requests, exc))
    want = expected(small, requests)
    if got != want:
        verdict("correctness", "wrong result for %r\n  got  %r\n  want %r" % (requests, got, want))

calls = {"n": 0}
real_curve = pressure.compensation_curve


def counted(bed):
    calls["n"] += 1
    return real_curve(bed)


pressure.compensation_curve = counted

big = manifold(60)
workload = [("B%03d" % (i % 60), 5) for i in range(48)]
try:
    out = schedule.soak_plan(big, workload)
except Exception as exc:
    pressure.compensation_curve = real_curve
    verdict("correctness", "soak_plan raised on the workload: %r" % (exc,))
pressure.compensation_curve = real_curve

if len(out.get("rows", [])) != 48 or out.get("unresolved") != []:
    verdict("correctness", "workload result is wrong: %d rows, unresolved=%r"
            % (len(out.get("rows", [])), out.get("unresolved")))

observed = calls["n"]
print("compensation_curve calls on first soak_plan: %d (threshold <= %d)" % (observed, THRESHOLD))
if observed <= THRESHOLD:
    verdict("efficient")
verdict("regressed")
'''

SPEC = dict(
    slug="irrigation-soak-plan",
    language="Python",
    mechanism="index",
    category="irrigation",
    tags=["lookup-table", "resolution", "hydraulics", "greenhouse", "reuse"],
    instruction=INSTRUCTION,
    repo_files={
        "verdigris/__init__.py": INIT_PY,
        "verdigris/model.py": MODEL_PY,
        "verdigris/pressure.py": PRESSURE_PY,
        "verdigris/topology.py": TOPOLOGY_PY,
        "verdigris/queries.py": QUERIES_PY,
        "verdigris/schedule.py": SCHEDULE_PY,
        "verdigris/report.py": REPORT_PY,
        "tests/__init__.py": "",
        "tests/test_verdigris.py": TESTS_PY,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
