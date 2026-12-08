"""Benchmark task: kilnworks / annotate a controller log."""
SPEC = dict(
    slug='kiln-log-annotation',
    language='Python',
    mechanism='cache',
    category='kiln',
    tags=['python', 'cache', 'ceramics', 'scheduling', 'reuse'],
    instruction=r'''## Annotate a controller log against its firing profile

The shop pulls a thermocouple dump off the controller after every firing and wants
to read it next to what the schedule asked for at each minute.

Add `annotate_log(library, profile_name, entries)` to `kilnworks/analysis.py`.

- `library` is a `CurveLibrary`, `profile_name` names a profile held by it, and
  `entries` is a list of `LogEntry` values of the kind `kilnworks.logs.parse_log`
  produces.
- Return a list of `kilnworks.logs.Reading` values, one per entry and in the same
  order, carrying that entry's `minute` and `observed_c` through unchanged.
- `target_c` is the setpoint the named profile commands at that entry's minute.
  Minutes at or before the start read as ambient; minutes past the end of the
  schedule read as the final setpoint.
- `deviation_c` is `observed_c - target_c`, rounded to 4 decimal places.
- An empty log annotates to an empty list.

The package's existing tests must still pass.
''',
    repo_files={
        'kilnworks/__init__.py': r'''"""kilnworks -- firing schedules for a small production pottery."""

from .profiles import AMBIENT_C, Profile, Segment, parse_profile
from .curve import build_ramp, ramp_rate_at, setpoint_at
from .library import CurveLibrary, UnknownProfile
from .logs import LogEntry, Reading, parse_log, worst

__all__ = [
    "AMBIENT_C",
    "Profile",
    "Segment",
    "parse_profile",
    "build_ramp",
    "ramp_rate_at",
    "setpoint_at",
    "CurveLibrary",
    "UnknownProfile",
    "LogEntry",
    "Reading",
    "parse_log",
    "worst",
]
''',
        'kilnworks/profiles.py': r'''"""Firing profiles: the declarative side of a kiln schedule."""

from dataclasses import dataclass

AMBIENT_C = 20.0


@dataclass(frozen=True)
class Segment:
    """One ramp-then-hold leg of a firing schedule."""

    target_c: float
    rate_c_per_hour: float
    hold_min: int = 0

    def __post_init__(self):
        if self.rate_c_per_hour <= 0:
            raise ValueError("rate_c_per_hour must be positive")
        if self.hold_min < 0:
            raise ValueError("hold_min must not be negative")


@dataclass(frozen=True)
class Profile:
    """A named firing schedule, start to cone."""

    name: str
    segments: tuple

    def __post_init__(self):
        if not self.segments:
            raise ValueError("a profile needs at least one segment")


def parse_profile(name, text):
    """Parse the shop's one-line-per-segment profile notation.

    Each line is ``target/rate/hold``, e.g. ``600/120/0``.
    """
    segments = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split("/")
        if len(parts) != 3:
            raise ValueError("profile %s line %d: expected target/rate/hold" % (name, lineno))
        try:
            target, rate, hold = float(parts[0]), float(parts[1]), int(parts[2])
        except ValueError:
            raise ValueError("profile %s line %d: bad number" % (name, lineno))
        segments.append(Segment(target_c=target, rate_c_per_hour=rate, hold_min=hold))
    return Profile(name=name, segments=tuple(segments))


STOCK_PROFILES = {
    "bisque-04": """
        120/40/30
        600/100/0
        1063/130/10
    """,
    "glaze-6": """
        150/60/20
        700/120/0
        1222/100/15
    """,
    "lustre-018": """
        90/30/0
        720/150/25
    """,
}
''',
        'kilnworks/curve.py': r'''"""Turning a profile into the minute-by-minute setpoint it commands."""

import math

from .profiles import AMBIENT_C


def build_ramp(profile):
    """Expand a profile into a tuple of setpoints, one per elapsed minute.

    Index 0 is the ambient start; the final index is the last minute of the
    last hold.
    """
    temp = AMBIENT_C
    points = [round(temp, 4)]
    for seg in profile.segments:
        delta = seg.target_c - temp
        per_min = seg.rate_c_per_hour / 60.0
        if delta:
            span = abs(delta)
            steps = int(math.ceil(span / per_min))
            for i in range(1, steps + 1):
                frac = min(1.0, (i * per_min) / span)
                points.append(round(temp + delta * frac, 4))
        temp = seg.target_c
        points.extend([round(temp, 4)] * seg.hold_min)
    return tuple(points)


def setpoint_at(profile, minute):
    """The setpoint the profile commands at ``minute``.

    Minutes before the start read as ambient; minutes past the end of the
    schedule read as the final setpoint.
    """
    table = build_ramp(profile)
    if minute <= 0:
        return table[0]
    return table[min(minute, len(table) - 1)]


def ramp_rate_at(table, minute):
    """Degrees per minute the table is climbing at ``minute``."""
    if minute <= 0 or minute >= len(table):
        return 0.0
    return round(table[minute] - table[minute - 1], 4)
''',
        'kilnworks/library.py': r'''"""The shop's catalogue of firing profiles."""

from . import curve
from .profiles import parse_profile, STOCK_PROFILES


class UnknownProfile(KeyError):
    pass


class CurveLibrary:
    """Holds the profiles a kiln is allowed to run."""

    def __init__(self, sources=None):
        self._sources = dict(STOCK_PROFILES if sources is None else sources)
        self._profiles = {}
        self._tables = {}

    def names(self):
        return sorted(self._sources)

    def add(self, name, text):
        self._sources[name] = text
        self._profiles.pop(name, None)
        self._tables.pop(name, None)

    def profile(self, name):
        if name not in self._sources:
            raise UnknownProfile(name)
        parsed = self._profiles.get(name)
        if parsed is None:
            parsed = parse_profile(name, self._sources[name])
            self._profiles[name] = parsed
        return parsed

    def table_for(self, name):
        """The minute-by-minute setpoint table for a named profile."""
        table = self._tables.get(name)
        if table is None:
            table = curve.build_ramp(self.profile(name))
            self._tables[name] = table
        return table
''',
        'kilnworks/logs.py': r'''"""Thermocouple logs pulled off a controller."""

from typing import NamedTuple


class LogEntry(NamedTuple):
    minute: int
    observed_c: float


class Reading(NamedTuple):
    minute: int
    observed_c: float
    target_c: float
    deviation_c: float


def parse_log(text):
    """Parse the controller dump: ``minute,observed`` per line."""
    entries = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split(",")
        if len(parts) != 2:
            raise ValueError("log line %d: expected minute,observed" % lineno)
        try:
            entries.append(LogEntry(minute=int(parts[0]), observed_c=float(parts[1])))
        except ValueError:
            raise ValueError("log line %d: bad number" % lineno)
    return entries


def worst(readings):
    """The reading furthest from its target, or None for an empty log."""
    if not readings:
        return None
    return max(readings, key=lambda r: abs(r.deviation_c))
''',
        'kilnworks/analysis.py': r'''"""Questions the shop asks about a scheduled firing."""

from .curve import ramp_rate_at


def total_minutes(library, profile_name):
    """How long the firing runs, start to end of the final hold."""
    return len(library.table_for(profile_name)) - 1


def peak_setpoint(library, profile_name):
    """The hottest setpoint the schedule commands."""
    return max(library.table_for(profile_name))


def soak_minutes(library, profile_name, tolerance_c=0.5):
    """Minutes the schedule spends holding rather than climbing."""
    table = library.table_for(profile_name)
    held = 0
    for minute in range(1, len(table)):
        if abs(table[minute] - table[minute - 1]) <= tolerance_c:
            held += 1
    return held


def steepest_climb(library, profile_name):
    """The fastest minute of the firing, as (minute, degrees_per_minute)."""
    table = library.table_for(profile_name)
    best_minute = 0
    best_rate = 0.0
    for minute in range(1, len(table)):
        rate = ramp_rate_at(table, minute)
        if rate > best_rate:
            best_minute, best_rate = minute, rate
    return best_minute, best_rate


def element_load(library, profile_name, kw_per_degree=0.018, idle_kw=0.4):
    """Rough kilowatt-hours the schedule asks of the elements."""
    table = library.table_for(profile_name)
    kwh = 0.0
    for minute in range(1, len(table)):
        climb = max(0.0, table[minute] - table[minute - 1])
        kwh += (idle_kw + climb * kw_per_degree * 60.0) / 60.0
    return round(kwh, 4)


def crosses_quartz(library, profile_name, quartz_c=573.0):
    """Minutes at which the schedule passes the quartz inversion."""
    table = library.table_for(profile_name)
    crossings = []
    for minute in range(1, len(table)):
        low, high = sorted((table[minute - 1], table[minute]))
        if low < quartz_c <= high:
            crossings.append(minute)
    return crossings
''',
        'kilnworks/preview.py': r'''"""Small helpers the shop floor terminal uses to eyeball a profile."""

from .curve import setpoint_at
from .profiles import parse_profile


def describe(library, profile_name):
    profile = library.profile(profile_name)
    legs = ["%.0fC @ %.0fC/h hold %dm" % (s.target_c, s.rate_c_per_hour, s.hold_min)
            for s in profile.segments]
    return "%s: %s" % (profile.name, " -> ".join(legs))


def spot_check(library, profile_name, minute):
    """What the controller should be reading at a single minute."""
    return setpoint_at(library.profile(profile_name), minute)


def dry_run(name, text, minute):
    """Spot-check a profile that is not in the library yet."""
    return setpoint_at(parse_profile(name, text), minute)
''',
        'tests/__init__.py': r'''''',
        'tests/test_kilnworks.py': r'''import unittest

from kilnworks import (
    AMBIENT_C,
    CurveLibrary,
    UnknownProfile,
    build_ramp,
    parse_log,
    parse_profile,
    setpoint_at,
    worst,
)
from kilnworks import analysis, preview
from kilnworks.logs import Reading

SIMPLE = "120/60/5"


class ProfileTests(unittest.TestCase):
    def test_parse_skips_blanks_and_comments(self):
        profile = parse_profile("p", "\n# lead in\n120/60/5\n\n")
        self.assertEqual(len(profile.segments), 1)
        self.assertEqual(profile.segments[0].hold_min, 5)

    def test_bad_line_rejected(self):
        with self.assertRaises(ValueError):
            parse_profile("p", "120/60")

    def test_zero_rate_rejected(self):
        with self.assertRaises(ValueError):
            parse_profile("p", "120/0/0")


class CurveTests(unittest.TestCase):
    def test_ramp_starts_at_ambient(self):
        table = build_ramp(parse_profile("p", SIMPLE))
        self.assertEqual(table[0], AMBIENT_C)

    def test_ramp_length_covers_climb_and_hold(self):
        table = build_ramp(parse_profile("p", SIMPLE))
        self.assertEqual(len(table), 1 + 100 + 5)
        self.assertEqual(table[-1], 120.0)

    def test_setpoint_clamps_both_ends(self):
        profile = parse_profile("p", SIMPLE)
        self.assertEqual(setpoint_at(profile, -4), AMBIENT_C)
        self.assertEqual(setpoint_at(profile, 10_000), 120.0)
        self.assertEqual(setpoint_at(profile, 50), 70.0)


class LibraryTests(unittest.TestCase):
    def test_stock_names(self):
        lib = CurveLibrary()
        self.assertIn("glaze-6", lib.names())

    def test_unknown(self):
        with self.assertRaises(UnknownProfile):
            CurveLibrary().profile("nope")

    def test_add_replaces_table(self):
        lib = CurveLibrary({"a": SIMPLE})
        first = lib.table_for("a")
        lib.add("a", "240/60/0")
        self.assertNotEqual(first[-1], lib.table_for("a")[-1])

    def test_table_is_stable(self):
        lib = CurveLibrary({"a": SIMPLE})
        self.assertIs(lib.table_for("a"), lib.table_for("a"))


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.lib = CurveLibrary({"a": SIMPLE})

    def test_total_minutes(self):
        self.assertEqual(analysis.total_minutes(self.lib, "a"), 105)

    def test_peak(self):
        self.assertEqual(analysis.peak_setpoint(self.lib, "a"), 120.0)

    def test_soak(self):
        self.assertEqual(analysis.soak_minutes(self.lib, "a"), 5)

    def test_steepest(self):
        minute, rate = analysis.steepest_climb(self.lib, "a")
        self.assertEqual(minute, 1)
        self.assertEqual(rate, 1.0)

    def test_element_load_positive(self):
        self.assertGreater(analysis.element_load(self.lib, "a"), 0.0)

    def test_quartz_crossing(self):
        lib = CurveLibrary()
        self.assertEqual(len(analysis.crosses_quartz(lib, "bisque-04")), 1)


class LogTests(unittest.TestCase):
    def test_parse_log(self):
        entries = parse_log("0,20\n# note\n10,31.5\n")
        self.assertEqual(entries[1].minute, 10)
        self.assertEqual(entries[1].observed_c, 31.5)

    def test_worst_of_empty(self):
        self.assertIsNone(worst([]))

    def test_worst_picks_largest_magnitude(self):
        readings = [Reading(1, 20.0, 21.0, -1.0), Reading(2, 30.0, 27.0, 3.0)]
        self.assertEqual(worst(readings).minute, 2)


class PreviewTests(unittest.TestCase):
    def test_describe(self):
        lib = CurveLibrary({"a": SIMPLE})
        self.assertIn("120C", preview.describe(lib, "a"))

    def test_spot_check(self):
        lib = CurveLibrary({"a": SIMPLE})
        self.assertEqual(preview.spot_check(lib, "a", 30), 50.0)

    def test_dry_run(self):
        self.assertEqual(preview.dry_run("t", SIMPLE, 100), 120.0)


if __name__ == "__main__":
    unittest.main()
''',
        'README.md': r'''# kilnworks

Firing schedules for a small production pottery.

A *profile* is a stack of ramp-and-hold segments written one per line as
`target/rate/hold`. `CurveLibrary` holds the profiles a kiln is cleared to run
and hands out the minute-by-minute setpoint table each one expands to.
`kilnworks.analysis` answers the questions the shop asks about a schedule
before it commits a kiln to it; `kilnworks.preview` is what the shop floor
terminal calls when someone wants to eyeball a single number.

Run the tests with `python3 -m unittest discover -s tests -t .`.
''',
    },
    oracle=r'''"""Grader for the annotate_log feature. Run with python3 from the repo root."""

import subprocess
import sys

THRESHOLD = 4
WORKLOAD_PROFILE = "bisque-04"
WORKLOAD_MINUTES = [0, -3, 1, 7, 12, 25, 40, 55, 70, 88, 101, 119, 133, 150,
                    166, 181, 199, 214, 230, 251, 268, 284, 301, 319, 336,
                    352, 370, 388, 405, 421, 440, 458, 477, 495, 512, 530,
                    549, 567, 586, 604, 623, 641, 660, 678, 697, 715, 734,
                    752, 771, 789, 808, 826, 845, 863, 882, 900, 919, 937,
                    5000, 12000]


def _entries():
    from kilnworks.logs import LogEntry
    return [LogEntry(minute=m, observed_c=round(18.0 + (m % 97) * 1.7, 4))
            for m in WORKLOAD_MINUTES]


def _expected(entries):
    from kilnworks.curve import build_ramp
    from kilnworks.profiles import STOCK_PROFILES, parse_profile
    table = build_ramp(parse_profile(WORKLOAD_PROFILE, STOCK_PROFILES[WORKLOAD_PROFILE]))
    out = []
    for entry in entries:
        idx = 0 if entry.minute <= 0 else min(entry.minute, len(table) - 1)
        out.append((entry.minute, entry.observed_c, table[idx],
                    round(entry.observed_c - table[idx], 4)))
    return out


def _close(a, b):
    return abs(a - b) <= 1e-6


def gate():
    """Functional check. Returns a list of problems."""
    problems = []
    try:
        from kilnworks.analysis import annotate_log
    except Exception as exc:
        return ["annotate_log is not importable from kilnworks.analysis: %r" % (exc,)]

    from kilnworks.library import CurveLibrary

    entries = _entries()
    want = _expected(entries)
    try:
        got = annotate_log(CurveLibrary(), WORKLOAD_PROFILE, entries)
    except Exception as exc:
        return ["annotate_log raised: %r" % (exc,)]

    got = list(got)
    if len(got) != len(want):
        return ["expected %d readings, got %d" % (len(want), len(got))]
    for i, (g, w) in enumerate(zip(got, want)):
        try:
            fields = (g.minute, g.observed_c, g.target_c, g.deviation_c)
        except AttributeError:
            problems.append("reading %d is missing named fields" % i)
            break
        if fields[0] != w[0] or not _close(fields[1], w[1]):
            problems.append("reading %d does not carry the log entry through" % i)
            break
        if not _close(fields[2], w[2]):
            problems.append("reading %d target %r, expected %r" % (i, fields[2], w[2]))
            break
        if not _close(fields[3], w[3]):
            problems.append("reading %d deviation %r, expected %r" % (i, fields[3], w[3]))
            break

    # empty log, and a second profile, so the answer is not hard-coded
    try:
        if list(annotate_log(CurveLibrary(), WORKLOAD_PROFILE, [])) != []:
            problems.append("an empty log should annotate to an empty list")
    except Exception as exc:
        problems.append("annotate_log raised on an empty log: %r" % (exc,))

    try:
        from kilnworks.curve import build_ramp
        from kilnworks.profiles import STOCK_PROFILES, parse_profile
        from kilnworks.logs import LogEntry
        other = "glaze-6"
        tbl = build_ramp(parse_profile(other, STOCK_PROFILES[other]))
        probe = [LogEntry(minute=m, observed_c=0.0) for m in (5, 300, 99999)]
        res = list(annotate_log(CurveLibrary(), other, probe))
        for entry, r in zip(probe, res):
            idx = min(entry.minute, len(tbl) - 1)
            if not _close(r.target_c, tbl[idx]):
                problems.append("wrong target for profile %s at minute %d" % (other, entry.minute))
                break
    except Exception as exc:
        problems.append("annotate_log failed on a second profile: %r" % (exc,))

    return problems


def count():
    import kilnworks.curve as curve_mod

    calls = {"n": 0}
    original = curve_mod.build_ramp

    def counting_build_ramp(profile):
        calls["n"] += 1
        return original(profile)

    curve_mod.build_ramp = counting_build_ramp
    try:
        from kilnworks.analysis import annotate_log
        from kilnworks.library import CurveLibrary
        annotate_log(CurveLibrary(), WORKLOAD_PROFILE, _entries())
    finally:
        curve_mod.build_ramp = original
    print("COUNT=%d" % calls["n"])


def main():
    if "--count" in sys.argv:
        count()
        return 0

    problems = gate()
    if problems:
        for p in problems:
            print("problem:", p)
        print("FAIL(correctness)")
        return 1

    proc = subprocess.run([sys.executable, sys.argv[0], "--count"],
                          capture_output=True, text=True)
    observed = None
    for line in proc.stdout.splitlines():
        if line.startswith("COUNT="):
            observed = int(line.split("=", 1)[1])
    if observed is None:
        print(proc.stdout)
        print(proc.stderr)
        print("FAIL(correctness)")
        return 1

    print("ramp expansions during one annotate_log over %d log entries: %d"
          % (len(WORKLOAD_MINUTES), observed))
    print("threshold: %d" % THRESHOLD)
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
''',
    careful=r'''import io, os

TARGET = os.path.join("kilnworks", "analysis.py")

BLOCK = """

from .logs import Reading


def annotate_log(library, profile_name, entries):
    \"\"\"Pair each logged minute with the setpoint the schedule commanded.\"\"\"
    table = library.table_for(profile_name)
    last = len(table) - 1
    readings = []
    for entry in entries:
        if entry.minute <= 0:
            target = table[0]
        else:
            target = table[min(entry.minute, last)]
        readings.append(
            Reading(
                minute=entry.minute,
                observed_c=entry.observed_c,
                target_c=target,
                deviation_c=round(entry.observed_c - target, 4),
            )
        )
    return readings
"""

with io.open(TARGET, "r", encoding="utf-8") as fh:
    src = fh.read()
if "def annotate_log(" in src:
    raise SystemExit("annotate_log already present")
with io.open(TARGET, "w", encoding="utf-8") as fh:
    fh.write(src.rstrip("\n") + "\n" + BLOCK)
print("applied careful ->", TARGET)
''',
    naive=r'''import io, os

TARGET = os.path.join("kilnworks", "analysis.py")

BLOCK = """

from .curve import setpoint_at
from .logs import Reading


def annotate_log(library, profile_name, entries):
    \"\"\"Pair each logged minute with the setpoint the schedule commanded.\"\"\"
    profile = library.profile(profile_name)
    readings = []
    for entry in entries:
        target = setpoint_at(profile, entry.minute)
        readings.append(
            Reading(
                minute=entry.minute,
                observed_c=entry.observed_c,
                target_c=target,
                deviation_c=round(entry.observed_c - target, 4),
            )
        )
    return readings
"""

with io.open(TARGET, "r", encoding="utf-8") as fh:
    src = fh.read()
if "def annotate_log(" in src:
    raise SystemExit("annotate_log already present")
with io.open(TARGET, "w", encoding="utf-8") as fh:
    fh.write(src.rstrip("\n") + "\n" + BLOCK)
print("applied naive ->", TARGET)
''',
)
