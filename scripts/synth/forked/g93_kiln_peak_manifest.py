"""Benchmark task: kiln firing-profile scheduler, peak manifest feature."""

REPO_FILES = {}

REPO_FILES["kiln/__init__.py"] = r'''"""A small studio-kiln firing planner."""

from .curve import Step, CompiledProfile
from .library import RAW_PROFILES, compile_profile, curve_for
from .registry import ProfileRegistry
from .schedule import Booking, Scheduler
from .report import profile_summary, hold_table

__all__ = [
    "Step",
    "CompiledProfile",
    "RAW_PROFILES",
    "compile_profile",
    "curve_for",
    "ProfileRegistry",
    "Booking",
    "Scheduler",
    "profile_summary",
    "hold_table",
]
'''

REPO_FILES["kiln/curve.py"] = r'''"""Value types for an expanded firing curve."""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class Step:
    """One minute of a firing: the setpoint the controller should hold."""

    minute: int
    target_c: float


@dataclass(frozen=True)
class CompiledProfile:
    """A firing profile expanded into per-minute setpoints."""

    name: str
    steps: Tuple[Step, ...]
    total_minutes: int
    peak_c: int

    @property
    def peak_minute(self) -> int:
        best = self.steps[0]
        for step in self.steps:
            if step.target_c > best.target_c:
                best = step
        return best.minute

    @property
    def cooling_minutes(self) -> int:
        return self.total_minutes - self.peak_minute

    def setpoint_at(self, minute: int) -> float:
        if minute < 0:
            raise ValueError("minute must not be negative")
        if minute >= len(self.steps):
            return self.steps[-1].target_c
        return self.steps[minute].target_c
'''

REPO_FILES["kiln/library.py"] = r'''"""The studio's firing profiles and the expansion that turns them into curves."""

from .curve import Step, CompiledProfile

RAW_PROFILES = {
    "bisque-base": {
        "start_c": 20,
        "segments": [
            {"rate_c_per_hour": 60, "to_c": 200, "hold_minutes": 20},
            {"rate_c_per_hour": 100, "to_c": 600, "hold_minutes": 0},
            {"rate_c_per_hour": 140, "to_c": 950, "hold_minutes": 15},
        ],
        "cool_rate_c_per_hour": 150,
    },
    "bisque-extended": {
        "extends": "bisque-base",
        "append_segments": [
            {"rate_c_per_hour": 80, "to_c": 980, "hold_minutes": 30},
        ],
    },
    "glaze-mid": {
        "start_c": 20,
        "segments": [
            {"rate_c_per_hour": 90, "to_c": 300, "hold_minutes": 10},
            {"rate_c_per_hour": 130, "to_c": 800, "hold_minutes": 0},
            {"rate_c_per_hour": 110, "to_c": 1220, "hold_minutes": 25},
        ],
        "cool_rate_c_per_hour": 160,
    },
    "glaze-mid-vent": {
        "extends": "glaze-mid",
        "cool_rate_c_per_hour": 220,
    },
    "lustre-low": {
        "start_c": 20,
        "segments": [
            {"rate_c_per_hour": 120, "to_c": 400, "hold_minutes": 5},
            {"rate_c_per_hour": 150, "to_c": 760, "hold_minutes": 20},
        ],
        "cool_rate_c_per_hour": 180,
    },
    "salt-high": {
        "start_c": 20,
        "segments": [
            {"rate_c_per_hour": 70, "to_c": 250, "hold_minutes": 15},
            {"rate_c_per_hour": 120, "to_c": 900, "hold_minutes": 0},
            {"rate_c_per_hour": 95, "to_c": 1290, "hold_minutes": 40},
        ],
        "cool_rate_c_per_hour": 140,
    },
}

_INHERITED_KEYS = ("start_c", "cool_rate_c_per_hour")


def known_profiles():
    """Names the library can expand, in a stable order."""
    return sorted(RAW_PROFILES)


def resolve_raw(name):
    """Flatten a profile and its ancestors into one raw definition."""
    chain = []
    cursor = name
    seen = set()
    while cursor is not None:
        if cursor in seen:
            raise ValueError("profile inheritance loops at " + cursor)
        seen.add(cursor)
        raw = RAW_PROFILES[cursor]
        chain.append(raw)
        cursor = raw.get("extends")

    merged = {"name": name, "start_c": 20, "cool_rate_c_per_hour": 150, "segments": []}
    for raw in reversed(chain):
        if "segments" in raw:
            merged["segments"] = [dict(seg) for seg in raw["segments"]]
        for extra in raw.get("append_segments", ()):
            merged["segments"].append(dict(extra))
        for key in _INHERITED_KEYS:
            if key in raw:
                merged[key] = raw[key]
    if not merged["segments"]:
        raise ValueError("profile " + name + " has no segments")
    return merged


def expand_curve(resolved):
    """Walk a resolved profile minute by minute and emit its setpoints."""
    start = float(resolved["start_c"])
    current = start
    minute = 0
    steps = [Step(0, round(current, 3))]

    for seg in resolved["segments"]:
        rate = seg["rate_c_per_hour"] / 60.0
        target = float(seg["to_c"])
        if rate <= 0:
            raise ValueError("segment rate must be positive")
        if target < current:
            raise ValueError("segments must not descend before the cool leg")
        while current < target - 1e-9:
            current = min(target, current + rate)
            minute += 1
            steps.append(Step(minute, round(current, 3)))
        for _ in range(int(seg.get("hold_minutes", 0))):
            minute += 1
            steps.append(Step(minute, round(current, 3)))

    cool = resolved["cool_rate_c_per_hour"] / 60.0
    while current > start + 1e-9:
        current = max(start, current - cool)
        minute += 1
        steps.append(Step(minute, round(current, 3)))

    return tuple(steps)


def compile_profile(name):
    """Expand the named profile into a CompiledProfile."""
    resolved = resolve_raw(name)
    steps = expand_curve(resolved)
    peak = 0
    for step in steps:
        if step.target_c > peak:
            peak = step.target_c
    return CompiledProfile(
        name=name,
        steps=steps,
        total_minutes=steps[-1].minute,
        peak_c=int(round(peak)),
    )


def curve_for(name):
    """The firing curve of a named profile."""
    return compile_profile(name)
'''

REPO_FILES["kiln/registry.py"] = r'''"""The registry a controller session holds while it plans firings."""

from . import library


class ProfileRegistry:
    """Hands out compiled profiles for a planning session."""

    def __init__(self, names=None):
        self._compiled = {}
        for name in names or ():
            self.curve(name)

    def known(self, name):
        return name in library.RAW_PROFILES

    def curve(self, name):
        compiled = self._compiled.get(name)
        if compiled is None:
            compiled = library.compile_profile(name)
            self._compiled[name] = compiled
        return compiled

    def total_minutes(self, name):
        return self.curve(name).total_minutes

    def loaded(self):
        return sorted(self._compiled)

    def drop(self, name):
        self._compiled.pop(name, None)
'''

REPO_FILES["kiln/schedule.py"] = r'''"""Booking bookkeeping for the studio's kiln bays."""

from dataclasses import dataclass

from .registry import ProfileRegistry


@dataclass(frozen=True)
class Booking:
    piece_id: str
    profile: str
    bay: str
    day: int


class Scheduler:
    """Holds the bookings the studio has taken and answers questions about them."""

    def __init__(self, bookings, registry=None):
        self._bookings = list(bookings)
        self._registry = registry if registry is not None else ProfileRegistry()

    def bookings(self):
        return list(self._bookings)

    def add(self, booking):
        self._bookings.append(booking)

    def day_plan(self, day):
        """Bookings on one day, longest firing first."""
        rows = []
        for booking in self._bookings:
            if booking.day != day:
                continue
            if not self._registry.known(booking.profile):
                continue
            curve = self._registry.curve(booking.profile)
            rows.append((booking.piece_id, curve.total_minutes))
        rows.sort(key=lambda row: (-row[1], row[0]))
        return rows

    def bay_load(self, bay):
        """Total firing minutes booked into one bay."""
        minutes = 0
        for booking in self._bookings:
            if booking.bay != bay:
                continue
            if not self._registry.known(booking.profile):
                continue
            minutes += self._registry.curve(booking.profile).total_minutes
        return minutes

    def overruns(self, limit_minutes):
        """Piece ids whose firing runs past a shift limit."""
        late = []
        for booking in self._bookings:
            if not self._registry.known(booking.profile):
                continue
            if self._registry.curve(booking.profile).total_minutes > limit_minutes:
                late.append(booking.piece_id)
        late.sort()
        return late

    def unknown_profiles(self):
        names = set()
        for booking in self._bookings:
            if not self._registry.known(booking.profile):
                names.add(booking.profile)
        return sorted(names)
'''

REPO_FILES["kiln/report.py"] = r'''"""Human-readable write-ups for a single profile."""

from .library import curve_for


def profile_summary(name):
    curve = curve_for(name)
    return "{0}: peak {1}C over {2} min".format(
        curve.name, curve.peak_c, curve.total_minutes
    )


def hold_table(name):
    """Minutes the curve spends within 5C of its peak, as (minute, target) rows."""
    curve = curve_for(name)
    edge = curve.peak_c - 5
    return [(step.minute, step.target_c) for step in curve.steps if step.target_c >= edge]


def cooling_note(name):
    curve = curve_for(name)
    return "{0} cools for {1} min".format(curve.name, curve.cooling_minutes)
'''

REPO_FILES["tests/test_kiln.py"] = r'''import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kiln import library, report
from kiln.registry import ProfileRegistry
from kiln.schedule import Booking, Scheduler


class LibraryTests(unittest.TestCase):
    def test_known_profiles_sorted(self):
        self.assertEqual(library.known_profiles(), sorted(library.RAW_PROFILES))

    def test_inheritance_appends_segments(self):
        base = library.resolve_raw("bisque-base")
        child = library.resolve_raw("bisque-extended")
        self.assertEqual(len(child["segments"]), len(base["segments"]) + 1)
        self.assertEqual(child["cool_rate_c_per_hour"], base["cool_rate_c_per_hour"])

    def test_inheritance_overrides_scalars(self):
        child = library.resolve_raw("glaze-mid-vent")
        self.assertEqual(child["cool_rate_c_per_hour"], 220)
        self.assertEqual(
            child["segments"], library.resolve_raw("glaze-mid")["segments"]
        )

    def test_curve_starts_and_ends_cold(self):
        curve = library.compile_profile("lustre-low")
        self.assertEqual(curve.steps[0].minute, 0)
        self.assertEqual(curve.steps[0].target_c, 20)
        self.assertEqual(curve.steps[-1].target_c, 20)
        self.assertEqual(curve.total_minutes, len(curve.steps) - 1)

    def test_peak_matches_last_segment(self):
        self.assertEqual(library.compile_profile("glaze-mid").peak_c, 1220)
        self.assertEqual(library.compile_profile("salt-high").peak_c, 1290)
        self.assertEqual(library.compile_profile("bisque-extended").peak_c, 980)

    def test_venting_shortens_the_cool_leg(self):
        slow = library.compile_profile("glaze-mid")
        vented = library.compile_profile("glaze-mid-vent")
        self.assertEqual(slow.peak_c, vented.peak_c)
        self.assertLess(vented.total_minutes, slow.total_minutes)

    def test_setpoint_at_clamps_past_the_end(self):
        curve = library.curve_for("lustre-low")
        self.assertEqual(curve.setpoint_at(curve.total_minutes + 50), 20)
        with self.assertRaises(ValueError):
            curve.setpoint_at(-1)

    def test_unknown_profile_raises(self):
        with self.assertRaises(KeyError):
            library.compile_profile("no-such-profile")


class RegistryTests(unittest.TestCase):
    def test_curve_is_stable(self):
        reg = ProfileRegistry()
        self.assertIs(reg.curve("glaze-mid"), reg.curve("glaze-mid"))

    def test_preload_names(self):
        reg = ProfileRegistry(["glaze-mid", "lustre-low"])
        self.assertEqual(reg.loaded(), ["glaze-mid", "lustre-low"])

    def test_drop_then_reload(self):
        reg = ProfileRegistry(["salt-high"])
        reg.drop("salt-high")
        self.assertEqual(reg.loaded(), [])
        self.assertEqual(reg.total_minutes("salt-high"), reg.curve("salt-high").total_minutes)

    def test_known(self):
        reg = ProfileRegistry()
        self.assertTrue(reg.known("bisque-base"))
        self.assertFalse(reg.known("bisque-imaginary"))


def sample_bookings():
    return [
        Booking("p-001", "glaze-mid", "bay-a", 1),
        Booking("p-002", "lustre-low", "bay-a", 1),
        Booking("p-003", "salt-high", "bay-b", 2),
        Booking("p-004", "bisque-base", "bay-b", 1),
        Booking("p-005", "ghost-profile", "bay-a", 1),
    ]


class ScheduleTests(unittest.TestCase):
    def test_day_plan_orders_by_length(self):
        plan = Scheduler(sample_bookings()).day_plan(1)
        ids = [row[0] for row in plan]
        self.assertEqual(ids, ["p-001", "p-004", "p-002"])

    def test_bay_load_sums_known_profiles(self):
        sched = Scheduler(sample_bookings())
        expected = (
            library.compile_profile("glaze-mid").total_minutes
            + library.compile_profile("lustre-low").total_minutes
        )
        self.assertEqual(sched.bay_load("bay-a"), expected)

    def test_overruns(self):
        sched = Scheduler(sample_bookings())
        self.assertEqual(sched.overruns(100000), [])
        self.assertIn("p-003", sched.overruns(0))

    def test_unknown_profiles(self):
        self.assertEqual(Scheduler(sample_bookings()).unknown_profiles(), ["ghost-profile"])

    def test_add(self):
        sched = Scheduler([])
        sched.add(Booking("p-900", "lustre-low", "bay-c", 3))
        self.assertEqual(len(sched.bookings()), 1)


class ReportTests(unittest.TestCase):
    def test_profile_summary(self):
        self.assertTrue(report.profile_summary("glaze-mid").startswith("glaze-mid: peak 1220C"))

    def test_hold_table_covers_the_hold(self):
        rows = report.hold_table("salt-high")
        self.assertGreaterEqual(len(rows), 40)
        self.assertTrue(all(row[1] >= 1285 for row in rows))

    def test_cooling_note(self):
        self.assertIn("cools for", report.cooling_note("lustre-low"))


if __name__ == "__main__":
    unittest.main()
'''


INSTRUCTION = """## Peak manifest for a scheduler

`Scheduler` in `kiln/schedule.py` already answers `day_plan`, `bay_load` and
`overruns` for the bookings it holds. Studio staff want one flat listing they can
pin to the wall.

Add a `peak_manifest()` method to `Scheduler`. It takes no arguments and returns
a list of `(piece_id, peak_c, total_minutes)` tuples:

- one row per booking the scheduler holds whose profile the library defines;
- a booking naming a profile the library does not define is left out entirely;
- `peak_c` and `total_minutes` are the peak temperature and the run length of
  that booking's firing profile;
- rows are ordered by `peak_c` descending, then by `piece_id` ascending.

Two bookings of the same profile each get their own row. Existing methods and
tests must keep behaving exactly as they do now.
"""


CAREFUL = r"""
import io

METHOD = '''
    def peak_manifest(self):
        # (piece_id, peak_c, total_minutes) for every booking held.
        rows = []
        for booking in self._bookings:
            if not self._registry.known(booking.profile):
                continue
            curve = self._registry.curve(booking.profile)
            rows.append((booking.piece_id, curve.peak_c, curve.total_minutes))
        rows.sort(key=lambda row: (-row[1], row[0]))
        return rows
'''

path = "kiln/schedule.py"
with io.open(path, "r", encoding="utf-8") as handle:
    source = handle.read()
if not source.endswith("\n"):
    source += "\n"
source += METHOD
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(source)
print("applied careful -> " + path)
"""


NAIVE = r"""
import io

IMPORT_ANCHOR = "from .registry import ProfileRegistry\n"
EXTRA_IMPORTS = "from . import library\nfrom .library import curve_for\n"

METHOD = '''
    def peak_manifest(self):
        # (piece_id, peak_c, total_minutes) for every booking held.
        rows = []
        for booking in self._bookings:
            if booking.profile not in library.RAW_PROFILES:
                continue
            curve = curve_for(booking.profile)
            rows.append((booking.piece_id, curve.peak_c, curve.total_minutes))
        rows.sort(key=lambda row: (-row[1], row[0]))
        return rows
'''

path = "kiln/schedule.py"
with io.open(path, "r", encoding="utf-8") as handle:
    source = handle.read()
source = source.replace(IMPORT_ANCHOR, IMPORT_ANCHOR + EXTRA_IMPORTS, 1)
if not source.endswith("\n"):
    source += "\n"
source += METHOD
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(source)
print("applied naive -> " + path)
"""


ORACLE = r'''
import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 30
WORKLOAD_PROFILES = [
    "bisque-base",
    "bisque-extended",
    "glaze-mid",
    "glaze-mid-vent",
    "lustre-low",
    "salt-high",
]


def bail(reason):
    print("observed=n/a threshold=%d" % THRESHOLD)
    print("FAIL(%s)" % reason)
    raise SystemExit(0)


try:
    from kiln import library, schedule
except Exception as exc:
    print("import failed: %r" % (exc,))
    bail("correctness")

Booking = schedule.Booking
Scheduler = schedule.Scheduler

# ---------------------------------------------------------------- correctness
try:
    gate = [
        Booking("p-004", "lustre-low", "bay-a", 1),
        Booking("p-001", "glaze-mid", "bay-a", 1),
        Booking("p-002", "salt-high", "bay-b", 2),
        Booking("p-003", "glaze-mid-vent", "bay-b", 1),
        Booking("p-005", "ghost-profile", "bay-c", 3),
        Booking("p-000", "glaze-mid", "bay-c", 2),
    ]
    expected = []
    for booking in gate:
        if booking.profile not in library.RAW_PROFILES:
            continue
        curve = library.compile_profile(booking.profile)
        expected.append((booking.piece_id, curve.peak_c, curve.total_minutes))
    expected.sort(key=lambda row: (-row[1], row[0]))

    got = Scheduler(gate).peak_manifest()
    got = [tuple(row) for row in got]
except Exception as exc:
    print("peak_manifest raised: %r" % (exc,))
    bail("correctness")

if got != expected:
    print("expected %r" % (expected,))
    print("got      %r" % (got,))
    bail("correctness")

if Scheduler([]).peak_manifest() != []:
    bail("correctness")

# existing behaviour must be untouched
try:
    probe = Scheduler(gate)
    assert probe.unknown_profiles() == ["ghost-profile"]
    assert [row[0] for row in probe.day_plan(1)] == ["p-001", "p-003", "p-004"]
    assert probe.bay_load("bay-a") == (
        library.compile_profile("lustre-low").total_minutes
        + library.compile_profile("glaze-mid").total_minutes
    )
except Exception as exc:
    print("existing behaviour broke: %r" % (exc,))
    bail("correctness")

# ------------------------------------------------------------------- counting
calls = {"n": 0}
original = library.expand_curve


def counted(resolved):
    calls["n"] += 1
    return original(resolved)


library.expand_curve = counted
try:
    bookings = [
        Booking("piece-%04d" % i, WORKLOAD_PROFILES[i % len(WORKLOAD_PROFILES)],
                "bay-%d" % (i % 4), i % 5)
        for i in range(300)
    ]
    sched = Scheduler(bookings)
    manifest = sched.peak_manifest()
finally:
    library.expand_curve = original

if len(manifest) != 300:
    print("workload manifest had %d rows, expected 300" % len(manifest))
    bail("correctness")

observed = calls["n"]
print("observed=%d threshold=%d" % (observed, THRESHOLD))
if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''


SPEC = dict(
    slug="kiln-peak-manifest",
    language="Python",
    mechanism="cache",
    category="kiln",
    tags=["scheduling", "ceramics", "profiles", "reuse", "compiled-curve"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
