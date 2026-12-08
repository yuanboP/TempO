"""Benchmark task: kiln-load-preview.

Forked shape: a cost that is settled once and handed to every consumer, a
convenience wrapper that settles it again per call, and a feature whose obvious
spelling routes through the wrapper.
"""

_F_KILNWORKS___INIT__ = r'''"""kilnworks -- firing schedules for a studio pottery kiln room."""

from .kilns import Kiln, Atmosphere, atmosphere_for
from .wares import Ware, maturity_c, soak_floor
from .thermal import KilnModel, build_kiln_model
from .planning import FiringPlan, plan_with_model, plan_ware, schedule_firing, simulate_cooldown
from .loads import LoadSummary, rack_utilisation, describe_load

__all__ = [
    "Kiln",
    "Atmosphere",
    "atmosphere_for",
    "Ware",
    "maturity_c",
    "soak_floor",
    "KilnModel",
    "build_kiln_model",
    "FiringPlan",
    "plan_with_model",
    "plan_ware",
    "schedule_firing",
    "simulate_cooldown",
    "LoadSummary",
    "rack_utilisation",
    "describe_load",
]
'''

_F_KILNWORKS_KILNS = r'''"""Chambers in the kiln room and the atmosphere each one holds."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Kiln:
    """One chamber on the floor."""

    kiln_id: str
    chamber_litres: int
    element_kw: float
    insulation_r: int
    fuel: str
    vent_cfm: int


@dataclass(frozen=True)
class Atmosphere:
    """What the chamber breathes while it climbs."""

    kiln_id: str
    reduction: bool
    exchange_per_hour: float


def atmosphere_for(kiln):
    """Derive the working atmosphere of a chamber from its venting."""
    exchange = round(kiln.vent_cfm * 60.0 / max(kiln.chamber_litres, 1) / 35.3, 3)
    return Atmosphere(kiln.kiln_id, kiln.fuel != "electric", exchange)


def chamber_depth_cm(kiln):
    """Rough interior depth, used when stacking shelves."""
    return round((kiln.chamber_litres * 1000.0) ** (1.0 / 3.0), 1)
'''

_F_KILNWORKS_WARES = r'''"""Pieces that go into a chamber, and what each one asks of the firing."""

from dataclasses import dataclass

BODY_MATURITY = {
    "porcelain": 1280,
    "stoneware": 1240,
    "earthenware": 1060,
}

GLAZE_SOAK = {
    "celadon": 20,
    "tenmoku": 30,
    "matte": 15,
    "bare": 0,
}

GLAZE_LIFT = {
    "celadon": 10,
    "tenmoku": 20,
    "matte": 0,
    "bare": -20,
}


@dataclass(frozen=True)
class Ware:
    """A single piece waiting on the shelf."""

    tag: str
    body: str
    glaze: str
    thickness_mm: float
    mass_g: int


def maturity_c(ware):
    """Temperature at which this piece is done."""
    base = BODY_MATURITY[ware.body]
    return base + GLAZE_LIFT[ware.glaze]


def soak_floor(ware):
    """Minutes the piece needs held at peak before the glaze settles."""
    return GLAZE_SOAK[ware.glaze] + int(ware.thickness_mm // 4) * 5


def footprint_cm2(ware):
    """Shelf area the piece occupies."""
    return round(ware.mass_g / 22.0 + ware.thickness_mm * 3.0, 1)
'''

_F_KILNWORKS_THERMAL = r'''"""Thermal response of a chamber across its working bands."""

from dataclasses import dataclass

BANDS = (200, 400, 600, 800, 1000, 1100, 1200, 1300)


@dataclass(frozen=True)
class KilnModel:
    """How fast a chamber climbs, band by band, and how far behind it lags."""

    kiln_id: str
    lag_minutes: int
    response: tuple
    ceiling_c: int


def build_kiln_model(kiln):
    """Settle the chamber's climb rate in every band."""
    response = []
    carry = kiln.element_kw * 1000.0
    span = (kiln.chamber_litres * 1000.0) ** (1.0 / 3.0)
    for band in BANDS:
        loss = band / max(kiln.insulation_r, 1) * span
        rate = 0.0
        for _ in range(96):
            rate = (carry - loss) / (kiln.chamber_litres * 0.9 + 40.0) * 6.0
            carry = carry * 0.995 + kiln.element_kw * 5.0
        response.append((band, round(max(rate, 12.0), 2)))
    lag = int(kiln.chamber_litres / 8) + (0 if kiln.fuel == "electric" else 9)
    ceiling = 1300 if kiln.element_kw >= 9 else 1240
    return KilnModel(kiln.kiln_id, lag, tuple(response), ceiling)


def rate_at(model, temperature_c):
    """Climb rate the model gives for a temperature."""
    rate = model.response[0][1]
    for band, banded in model.response:
        if band <= temperature_c:
            rate = banded
    return rate


def band_of(temperature_c):
    """The working band a temperature falls in."""
    chosen = BANDS[0]
    for band in BANDS:
        if band <= temperature_c:
            chosen = band
    return chosen
'''

_F_KILNWORKS_PLANNING = r'''"""Turning a piece and a chamber into a firing plan."""

from dataclasses import dataclass

from . import kilns, thermal, wares


@dataclass(frozen=True)
class FiringPlan:
    """What the chamber will do for one piece."""

    tag: str
    peak_c: int
    soak_minutes: int
    ramp_c_per_hour: float
    risk: str


@dataclass(frozen=True)
class FiringSchedule:
    """A whole firing, top to bottom."""

    kiln_id: str
    plans: tuple
    peak_c: int
    total_minutes: int


def plan_with_model(model, atmosphere, ware):
    """Plan one piece against an already settled chamber model."""
    wanted = wares.maturity_c(ware)
    peak = min(wanted, model.ceiling_c)
    rate = thermal.rate_at(model, peak)
    ramp = round(rate * (1.0 - min(ware.thickness_mm, 20.0) / 50.0), 2)
    if atmosphere.reduction:
        ramp = round(ramp * 0.85, 2)
    soak = wares.soak_floor(ware) + model.lag_minutes
    if atmosphere.exchange_per_hour > 4.0:
        soak += 10
    if peak < wanted:
        risk = "underfired"
    elif ware.thickness_mm >= 14.0 and ramp > 90.0:
        risk = "shock"
    elif ware.mass_g > 3000 and soak < 45:
        risk = "cold-core"
    else:
        risk = "ok"
    return FiringPlan(ware.tag, peak, soak, ramp, risk)


def plan_ware(kiln, ware):
    """Plan one piece for a chamber."""
    return plan_with_model(thermal.build_kiln_model(kiln), kilns.atmosphere_for(kiln), ware)


def schedule_firing(kiln, ware_list):
    """Build the schedule for everything going in together."""
    model = thermal.build_kiln_model(kiln)
    atmosphere = kilns.atmosphere_for(kiln)
    plans = tuple(plan_with_model(model, atmosphere, w) for w in ware_list)
    peak = max((p.peak_c for p in plans), default=0)
    climb = int(peak / max(min((p.ramp_c_per_hour for p in plans), default=1.0), 1.0) * 60)
    total = climb + max((p.soak_minutes for p in plans), default=0) + model.lag_minutes
    return FiringSchedule(kiln.kiln_id, plans, peak, total)


def simulate_cooldown(kiln, ware_list):
    """Minutes from peak back down to handling temperature for each piece."""
    model = thermal.build_kiln_model(kiln)
    atmosphere = kilns.atmosphere_for(kiln)
    out = []
    for ware in ware_list:
        plan = plan_with_model(model, atmosphere, ware)
        drop = thermal.rate_at(model, plan.peak_c) * 0.4
        out.append((ware.tag, int((plan.peak_c - 60) / max(drop, 1.0) * 60) + model.lag_minutes))
    return tuple(out)


def hottest_band(kiln, ware_list):
    """The working band the firing tops out in."""
    model = thermal.build_kiln_model(kiln)
    atmosphere = kilns.atmosphere_for(kiln)
    peak = max((plan_with_model(model, atmosphere, w).peak_c for w in ware_list), default=0)
    return thermal.band_of(peak)
'''

_F_KILNWORKS_LOADS = r'''"""Packing a chamber: what fits, what it looks like on the shelves."""

from dataclasses import dataclass

from . import kilns, planning, thermal, wares


@dataclass(frozen=True)
class LoadSummary:
    """A read on how full a chamber is."""

    kiln_id: str
    piece_count: int
    shelf_cm2: float
    utilisation: float
    shelves: int


def rack_utilisation(kiln, ware_list):
    """How much of the chamber's shelf area a load takes up."""
    model = thermal.build_kiln_model(kiln)
    depth = kilns.chamber_depth_cm(kiln)
    usable = depth * depth * 0.62
    if model.lag_minutes > 30:
        usable *= 0.9
    used = sum(wares.footprint_cm2(w) for w in ware_list)
    return round(used / max(usable, 1.0), 3)


def shelf_count(kiln, ware_list):
    """Number of shelves the load needs."""
    depth = kilns.chamber_depth_cm(kiln)
    per_shelf = depth * depth * 0.62
    used = sum(wares.footprint_cm2(w) for w in ware_list)
    if used <= 0:
        return 0
    return int(used // per_shelf) + 1


def describe_load(kiln, ware_list):
    """Summarise a load without touching the firing schedule."""
    return LoadSummary(
        kiln_id=kiln.kiln_id,
        piece_count=len(ware_list),
        shelf_cm2=round(sum(wares.footprint_cm2(w) for w in ware_list), 1),
        utilisation=rack_utilisation(kiln, ware_list),
        shelves=shelf_count(kiln, ware_list),
    )


def heaviest_first(ware_list):
    """Pieces ordered so the heavy work sits low."""
    return tuple(sorted(ware_list, key=lambda w: (-w.mass_g, w.tag)))
'''

_F_KILNWORKS_FIXTURES = r'''"""Chambers and stock pieces the studio keeps on hand."""

from .kilns import Kiln
from .wares import Ware

BISQUE_ROOM = Kiln("bisque-1", 190, 10.5, 14, "electric", 55)
SALT_KILN = Kiln("salt-2", 320, 8.0, 11, "propane", 120)
TEST_KILN = Kiln("test-3", 28, 3.2, 9, "electric", 12)

KILNS = {k.kiln_id: k for k in (BISQUE_ROOM, SALT_KILN, TEST_KILN)}

_BODIES = ("porcelain", "stoneware", "earthenware")
_GLAZES = ("celadon", "tenmoku", "matte", "bare")


def sample_wares(count):
    """A repeatable spread of pieces for trying a chamber out."""
    out = []
    for i in range(count):
        body = _BODIES[i % 3]
        glaze = _GLAZES[(i * 3) % 4]
        thickness = 4.0 + (i % 6) * 2.5
        mass = 400 + (i % 11) * 420
        out.append(Ware("w%03d" % i, body, glaze, thickness, mass))
    return tuple(out)
'''

_F_TESTS___INIT__ = r''''''

_F_TESTS_TEST_THERMAL = r'''import unittest

from kilnworks import fixtures, thermal


class BuildKilnModelTests(unittest.TestCase):
    def test_model_covers_every_band(self):
        model = thermal.build_kiln_model(fixtures.BISQUE_ROOM)
        self.assertEqual(tuple(b for b, _ in model.response), thermal.BANDS)

    def test_model_is_stable(self):
        a = thermal.build_kiln_model(fixtures.SALT_KILN)
        b = thermal.build_kiln_model(fixtures.SALT_KILN)
        self.assertEqual(a, b)

    def test_fuel_adds_lag(self):
        electric = thermal.build_kiln_model(fixtures.BISQUE_ROOM)
        propane = thermal.build_kiln_model(fixtures.SALT_KILN)
        self.assertGreater(propane.lag_minutes, electric.lag_minutes)

    def test_small_kiln_has_lower_ceiling(self):
        model = thermal.build_kiln_model(fixtures.TEST_KILN)
        self.assertEqual(model.ceiling_c, 1240)

    def test_rate_at_picks_the_band(self):
        model = thermal.build_kiln_model(fixtures.BISQUE_ROOM)
        self.assertEqual(thermal.rate_at(model, 1205), model.response[6][1])
        self.assertEqual(thermal.band_of(1205), 1200)


if __name__ == "__main__":
    unittest.main()
'''

_F_TESTS_TEST_PLANNING = r'''import unittest

from kilnworks import fixtures, kilns, planning, thermal, wares


class PlanWareTests(unittest.TestCase):
    def test_plan_ware_matches_the_model_path(self):
        kiln = fixtures.BISQUE_ROOM
        ware = fixtures.sample_wares(4)[2]
        model = thermal.build_kiln_model(kiln)
        atmosphere = kilns.atmosphere_for(kiln)
        self.assertEqual(
            planning.plan_ware(kiln, ware),
            planning.plan_with_model(model, atmosphere, ware),
        )

    def test_peak_is_capped_by_the_ceiling(self):
        ware = wares.Ware("t1", "porcelain", "tenmoku", 6.0, 900)
        plan = planning.plan_ware(fixtures.TEST_KILN, ware)
        self.assertEqual(plan.peak_c, 1240)
        self.assertEqual(plan.risk, "underfired")

    def test_bare_earthenware_soaks_least(self):
        bare = wares.Ware("t2", "earthenware", "bare", 4.0, 300)
        glazed = wares.Ware("t3", "earthenware", "tenmoku", 4.0, 300)
        kiln = fixtures.BISQUE_ROOM
        self.assertLess(
            planning.plan_ware(kiln, bare).soak_minutes,
            planning.plan_ware(kiln, glazed).soak_minutes,
        )

    def test_schedule_covers_every_piece(self):
        load = fixtures.sample_wares(7)
        schedule = planning.schedule_firing(fixtures.SALT_KILN, load)
        self.assertEqual(len(schedule.plans), 7)
        self.assertEqual(schedule.peak_c, max(p.peak_c for p in schedule.plans))
        self.assertGreater(schedule.total_minutes, 0)

    def test_cooldown_reports_one_entry_per_piece(self):
        load = fixtures.sample_wares(5)
        cooled = planning.simulate_cooldown(fixtures.BISQUE_ROOM, load)
        self.assertEqual(tuple(t for t, _ in cooled), tuple(w.tag for w in load))

    def test_hottest_band(self):
        load = fixtures.sample_wares(6)
        self.assertIn(planning.hottest_band(fixtures.BISQUE_ROOM, load), thermal.BANDS)


if __name__ == "__main__":
    unittest.main()
'''

_F_TESTS_TEST_LOADS = r'''import unittest

from kilnworks import fixtures, loads, wares


class LoadTests(unittest.TestCase):
    def test_empty_load(self):
        summary = loads.describe_load(fixtures.BISQUE_ROOM, ())
        self.assertEqual(summary.piece_count, 0)
        self.assertEqual(summary.shelves, 0)

    def test_summary_counts_pieces(self):
        load = fixtures.sample_wares(9)
        summary = loads.describe_load(fixtures.SALT_KILN, load)
        self.assertEqual(summary.piece_count, 9)
        self.assertEqual(summary.kiln_id, "salt-2")
        self.assertGreater(summary.shelf_cm2, 0.0)

    def test_utilisation_grows_with_the_load(self):
        small = loads.rack_utilisation(fixtures.TEST_KILN, fixtures.sample_wares(3))
        large = loads.rack_utilisation(fixtures.TEST_KILN, fixtures.sample_wares(12))
        self.assertGreater(large, small)

    def test_heaviest_first(self):
        load = fixtures.sample_wares(6)
        ordered = loads.heaviest_first(load)
        masses = [w.mass_g for w in ordered]
        self.assertEqual(masses, sorted(masses, reverse=True))

    def test_footprint(self):
        ware = wares.Ware("t9", "stoneware", "matte", 10.0, 2200)
        self.assertGreater(wares.footprint_cm2(ware), 0.0)


if __name__ == "__main__":
    unittest.main()
'''

_ORACLE = r'''"""Grade kiln-load-preview: correctness first, then the observed count."""

import sys
import traceback

THRESHOLD = 3
WORKLOAD_PIECES = 40


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


try:
    from kilnworks import fixtures, loads, planning, thermal
except Exception:
    traceback.print_exc()
    fail("correctness", "kilnworks did not import")

if not hasattr(loads, "preview_load"):
    fail("correctness", "kilnworks.loads.preview_load is missing")


def expected(kiln, ware_list):
    plans = [planning.plan_ware(kiln, w) for w in ware_list]
    rows = [(p.tag, p.peak_c, p.soak_minutes, p.risk) for p in plans]
    hottest = None
    best = None
    for tag, peak, _soak, _risk in rows:
        if best is None or peak > best:
            best = peak
            hottest = tag
    return {
        "kiln_id": kiln.kiln_id,
        "rows": rows,
        "total_soak_minutes": sum(r[2] for r in rows),
        "hottest_tag": hottest,
        "at_risk": tuple(r[0] for r in rows if r[3] != "ok"),
    }


def gate():
    cases = [
        (fixtures.SALT_KILN, fixtures.sample_wares(6)),
        (fixtures.TEST_KILN, fixtures.sample_wares(11)),
        (fixtures.BISQUE_ROOM, fixtures.sample_wares(17)),
        (fixtures.BISQUE_ROOM, ()),
        (fixtures.SALT_KILN, fixtures.sample_wares(1)),
    ]
    for kiln, ware_list in cases:
        label = "%s/%d" % (kiln.kiln_id, len(ware_list))
        try:
            got = loads.preview_load(kiln, ware_list)
        except Exception:
            traceback.print_exc()
            fail("correctness", "preview_load raised on %s" % label)
        want = expected(kiln, ware_list)

        if getattr(got, "kiln_id", None) != want["kiln_id"]:
            fail("correctness", "%s: kiln_id was %r" % (label, getattr(got, "kiln_id", None)))

        entries = getattr(got, "entries", None)
        if entries is None:
            fail("correctness", "%s: no entries attribute" % label)
        entries = list(entries)
        if len(entries) != len(want["rows"]):
            fail("correctness", "%s: %d entries, expected %d" % (label, len(entries), len(want["rows"])))
        for got_entry, row in zip(entries, want["rows"]):
            actual = (
                getattr(got_entry, "tag", None),
                getattr(got_entry, "peak_c", None),
                getattr(got_entry, "soak_minutes", None),
                getattr(got_entry, "risk", None),
            )
            if actual != row:
                fail("correctness", "%s: entry %r, expected %r" % (label, actual, row))

        if getattr(got, "total_soak_minutes", None) != want["total_soak_minutes"]:
            fail(
                "correctness",
                "%s: total_soak_minutes was %r, expected %r"
                % (label, getattr(got, "total_soak_minutes", None), want["total_soak_minutes"]),
            )
        if getattr(got, "hottest_tag", "?") != want["hottest_tag"]:
            fail(
                "correctness",
                "%s: hottest_tag was %r, expected %r"
                % (label, getattr(got, "hottest_tag", "?"), want["hottest_tag"]),
            )
        if tuple(getattr(got, "at_risk", ())) != want["at_risk"]:
            fail(
                "correctness",
                "%s: at_risk was %r, expected %r"
                % (label, tuple(getattr(got, "at_risk", ())), want["at_risk"]),
            )


gate()

real_build = thermal.build_kiln_model
observed = []


def counted(kiln):
    observed.append(kiln.kiln_id)
    return real_build(kiln)


thermal.build_kiln_model = counted
try:
    loads.preview_load(fixtures.BISQUE_ROOM, fixtures.sample_wares(WORKLOAD_PIECES))
except Exception:
    thermal.build_kiln_model = real_build
    traceback.print_exc()
    fail("correctness", "preview_load raised on the %d-piece load" % WORKLOAD_PIECES)
finally:
    thermal.build_kiln_model = real_build

count = len(observed)
print("pieces in the load: %d" % WORKLOAD_PIECES)
print("build_kiln_model calls: %d" % count)
print("threshold: %d" % THRESHOLD)
if count <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''

_CAREFUL_LOADS = r'''"""Packing a chamber: what fits, what it looks like on the shelves."""

from dataclasses import dataclass

from . import kilns, planning, thermal, wares


@dataclass(frozen=True)
class LoadSummary:
    """A read on how full a chamber is."""

    kiln_id: str
    piece_count: int
    shelf_cm2: float
    utilisation: float
    shelves: int


@dataclass(frozen=True)
class LoadEntry:
    """One line on the kiln room board."""

    tag: str
    peak_c: int
    soak_minutes: int
    risk: str


@dataclass(frozen=True)
class LoadPreview:
    """What a chamber is about to do, before the door closes."""

    kiln_id: str
    entries: tuple
    total_soak_minutes: int
    hottest_tag: object
    at_risk: tuple


def rack_utilisation(kiln, ware_list):
    """How much of the chamber's shelf area a load takes up."""
    model = thermal.build_kiln_model(kiln)
    depth = kilns.chamber_depth_cm(kiln)
    usable = depth * depth * 0.62
    if model.lag_minutes > 30:
        usable *= 0.9
    used = sum(wares.footprint_cm2(w) for w in ware_list)
    return round(used / max(usable, 1.0), 3)


def shelf_count(kiln, ware_list):
    """Number of shelves the load needs."""
    depth = kilns.chamber_depth_cm(kiln)
    per_shelf = depth * depth * 0.62
    used = sum(wares.footprint_cm2(w) for w in ware_list)
    if used <= 0:
        return 0
    return int(used // per_shelf) + 1


def describe_load(kiln, ware_list):
    """Summarise a load without touching the firing schedule."""
    return LoadSummary(
        kiln_id=kiln.kiln_id,
        piece_count=len(ware_list),
        shelf_cm2=round(sum(wares.footprint_cm2(w) for w in ware_list), 1),
        utilisation=rack_utilisation(kiln, ware_list),
        shelves=shelf_count(kiln, ware_list),
    )


def preview_load(kiln, ware_list):
    """Board view of a load: peak, soak and risk for every piece going in."""
    model = thermal.build_kiln_model(kiln)
    atmosphere = kilns.atmosphere_for(kiln)
    entries = []
    for ware in ware_list:
        plan = planning.plan_with_model(model, atmosphere, ware)
        entries.append(LoadEntry(plan.tag, plan.peak_c, plan.soak_minutes, plan.risk))
    entries = tuple(entries)
    hottest = None
    best = None
    for entry in entries:
        if best is None or entry.peak_c > best:
            best = entry.peak_c
            hottest = entry.tag
    return LoadPreview(
        kiln_id=kiln.kiln_id,
        entries=entries,
        total_soak_minutes=sum(e.soak_minutes for e in entries),
        hottest_tag=hottest,
        at_risk=tuple(e.tag for e in entries if e.risk != "ok"),
    )


def heaviest_first(ware_list):
    """Pieces ordered so the heavy work sits low."""
    return tuple(sorted(ware_list, key=lambda w: (-w.mass_g, w.tag)))
'''

_NAIVE_LOADS = r'''"""Packing a chamber: what fits, what it looks like on the shelves."""

from dataclasses import dataclass

from . import kilns, planning, thermal, wares


@dataclass(frozen=True)
class LoadSummary:
    """A read on how full a chamber is."""

    kiln_id: str
    piece_count: int
    shelf_cm2: float
    utilisation: float
    shelves: int


@dataclass(frozen=True)
class LoadEntry:
    """One line on the kiln room board."""

    tag: str
    peak_c: int
    soak_minutes: int
    risk: str


@dataclass(frozen=True)
class LoadPreview:
    """What a chamber is about to do, before the door closes."""

    kiln_id: str
    entries: tuple
    total_soak_minutes: int
    hottest_tag: object
    at_risk: tuple


def rack_utilisation(kiln, ware_list):
    """How much of the chamber's shelf area a load takes up."""
    model = thermal.build_kiln_model(kiln)
    depth = kilns.chamber_depth_cm(kiln)
    usable = depth * depth * 0.62
    if model.lag_minutes > 30:
        usable *= 0.9
    used = sum(wares.footprint_cm2(w) for w in ware_list)
    return round(used / max(usable, 1.0), 3)


def shelf_count(kiln, ware_list):
    """Number of shelves the load needs."""
    depth = kilns.chamber_depth_cm(kiln)
    per_shelf = depth * depth * 0.62
    used = sum(wares.footprint_cm2(w) for w in ware_list)
    if used <= 0:
        return 0
    return int(used // per_shelf) + 1


def describe_load(kiln, ware_list):
    """Summarise a load without touching the firing schedule."""
    return LoadSummary(
        kiln_id=kiln.kiln_id,
        piece_count=len(ware_list),
        shelf_cm2=round(sum(wares.footprint_cm2(w) for w in ware_list), 1),
        utilisation=rack_utilisation(kiln, ware_list),
        shelves=shelf_count(kiln, ware_list),
    )


def preview_load(kiln, ware_list):
    """Board view of a load: peak, soak and risk for every piece going in."""
    entries = tuple(
        LoadEntry(plan.tag, plan.peak_c, plan.soak_minutes, plan.risk)
        for plan in (planning.plan_ware(kiln, w) for w in ware_list)
    )
    hottest = None
    best = None
    for entry in entries:
        if best is None or entry.peak_c > best:
            best = entry.peak_c
            hottest = entry.tag
    return LoadPreview(
        kiln_id=kiln.kiln_id,
        entries=entries,
        total_soak_minutes=sum(e.soak_minutes for e in entries),
        hottest_tag=hottest,
        at_risk=tuple(e.tag for e in entries if e.risk != "ok"),
    )


def heaviest_first(ware_list):
    """Pieces ordered so the heavy work sits low."""
    return tuple(sorted(ware_list, key=lambda w: (-w.mass_g, w.tag)))
'''

_APPLY = 'import pathlib\n\npathlib.Path("kilnworks/loads.py").write_text(NEW_LOADS)\n'

_CAREFUL = 'NEW_LOADS = ' + repr(_CAREFUL_LOADS) + '\n\n' + _APPLY
_NAIVE = 'NEW_LOADS = ' + repr(_NAIVE_LOADS) + '\n\n' + _APPLY

_INSTRUCTION = r'''## Load preview for the kiln room board

Before anyone closes a chamber door, the studio wants the board outside it to
show what the firing is going to do to each piece in the load.

Add `preview_load(kiln, ware_list)` to `kilnworks/loads.py`. It returns a
`LoadPreview` with:

- `kiln_id` -- the chamber's id.
- `entries` -- a tuple of `LoadEntry(tag, peak_c, soak_minutes, risk)`, one per
  piece, in the order the pieces were handed in.
- `total_soak_minutes` -- the sum of every entry's `soak_minutes`.
- `hottest_tag` -- the tag of the entry with the highest `peak_c`. On a tie the
  earliest piece in input order wins. `None` when the load is empty.
- `at_risk` -- a tuple of the tags whose `risk` is anything other than `"ok"`,
  in input order.

Every entry's `peak_c`, `soak_minutes` and `risk` must be the values the chamber
would actually run for that piece -- the same ones the rest of the package
reports for it.

`LoadEntry` and `LoadPreview` are new frozen dataclasses in `kilnworks/loads.py`.
An empty `ware_list` gives no entries, a total of `0`, a `hottest_tag` of `None`
and an empty `at_risk`.

The package's existing tests must keep passing.
'''

SPEC = dict(
    slug="kiln-load-preview",
    language="Python",
    mechanism="batch",
    category="kiln",
    tags=["kiln", "firing", "ceramics", "scheduling", "shared-model"],
    instruction=_INSTRUCTION,
    repo_files={
        "kilnworks/__init__.py": _F_KILNWORKS___INIT__,
        "kilnworks/kilns.py": _F_KILNWORKS_KILNS,
        "kilnworks/wares.py": _F_KILNWORKS_WARES,
        "kilnworks/thermal.py": _F_KILNWORKS_THERMAL,
        "kilnworks/planning.py": _F_KILNWORKS_PLANNING,
        "kilnworks/loads.py": _F_KILNWORKS_LOADS,
        "kilnworks/fixtures.py": _F_KILNWORKS_FIXTURES,
        "tests/__init__.py": _F_TESTS___INIT__,
        "tests/test_thermal.py": _F_TESTS_TEST_THERMAL,
        "tests/test_planning.py": _F_TESTS_TEST_PLANNING,
        "tests/test_loads.py": _F_TESTS_TEST_LOADS,
    },
    oracle=_ORACLE,
    careful=_CAREFUL,
    naive=_NAIVE,
)
