"""Benchmark task: chandler / cue-sheet rendering.

Forked contract (from the Spark broadcast regression): a value that is expensive to
build is built once when the rig is loaded and handed to every consumer; a new
feature whose obvious implementation reaches a one-shot convenience helper rebuilds
it once per row.
"""

# --------------------------------------------------------------------------- repo

ERRORS_PY = '''"""Exception types raised across the package."""


class ChandlerError(Exception):
    pass


class UnknownProfile(ChandlerError):
    def __init__(self, name):
        super().__init__("no such profile: " + str(name))
        self.name = name


class UnknownTint(ChandlerError):
    def __init__(self, tint):
        super().__init__("profile does not define tint: " + str(tint))
        self.tint = tint
'''

INIT_PY = '''"""chandler -- colour and level bookkeeping for a lighting rig."""

__version__ = "0.6.2"
'''

PROFILES_PY = '''"""Fixture colour profiles that ship with the console."""

import math
from dataclasses import dataclass

from .errors import UnknownProfile


@dataclass(frozen=True)
class Profile:
    name: str
    gain: float
    curves: tuple


def _curve(seed, n=64):
    return tuple(round(0.5 + 0.5 * math.sin((seed + k) * 0.19), 6) for k in range(n))


PROFILES = {
    "tungsten-halogen": Profile("tungsten-halogen", 1.0, (_curve(1), _curve(7), _curve(13))),
    "led-array": Profile("led-array", 1.35, (_curve(3), _curve(11), _curve(23))),
    "arc-follow": Profile("arc-follow", 0.82, (_curve(5), _curve(17), _curve(29))),
}


def load_profile(name):
    try:
        return PROFILES[name]
    except KeyError:
        raise UnknownProfile(name) from None


def profile_names():
    return sorted(PROFILES)
'''

SPECTRUM_PY = '''"""Gamut construction.

A profile carries raw channel curves.  The console addresses colour by tint name,
so the curves are expanded into a full table of named swatches.
"""

import math
from dataclasses import dataclass

FAMILIES = ("amber", "cyan", "rose", "moss", "slate", "ivory")
STEPS = 32
TINT_NAMES = tuple("%s-%02d" % (family, i)
                   for family in FAMILIES
                   for i in range(1, STEPS + 1))


@dataclass(frozen=True)
class Swatch:
    name: str
    family: str
    step: int
    rgb: tuple
    hex: str


def _weight(step, k):
    return math.cos(step * 0.37 + k * 0.11)


def _channel(curve, step):
    acc = 0.0
    for k, point in enumerate(curve):
        acc += point * _weight(step, k)
    return acc


def _to_rgb(levels, gain):
    out = []
    for value in levels:
        scaled = (value * gain) % 1.0
        out.append(int(scaled * 255.0) & 0xFF)
    while len(out) < 3:
        out.append(0)
    return tuple(out[:3])


def build_gamut(profile):
    gamut = {}
    for name in TINT_NAMES:
        family, index = name.split("-")
        step = int(index)
        levels = [_channel(curve, step) for curve in profile.curves]
        rgb = _to_rgb(levels, profile.gain)
        gamut[name] = Swatch(name, family, step, rgb, "#%02X%02X%02X" % rgb)
    return gamut
'''

LEVELS_PY = '''"""Level arithmetic."""


def clamp_level(level):
    value = int(level)
    if value < 0:
        return 0
    if value > 100:
        return 100
    return value


def watt_draw(rated, level):
    return rated * (level / 100.0)
'''

ROWS_PY = '''"""The row shape every printed sheet is made of."""

from dataclasses import dataclass


@dataclass(frozen=True)
class RenderedRow:
    cue: str
    fixture: str
    tint: str
    hex: str
    level: int
    watts: float
'''

RIG_PY = '''"""The loaded rig: a profile, its gamut and the patched fixtures."""

from dataclasses import dataclass

from . import spectrum
from .profiles import load_profile


@dataclass(frozen=True)
class Fixture:
    name: str
    watts: float
    home_tint: str


class Rig:
    def __init__(self, profile_name, profile, gamut, fixtures):
        self.profile_name = profile_name
        self.profile = profile
        self.gamut = gamut
        self.fixtures = dict(fixtures)

    @classmethod
    def load(cls, profile_name, fixtures):
        profile = load_profile(profile_name)
        return cls(profile_name, profile, spectrum.build_gamut(profile), fixtures)

    def watts_for(self, fixture):
        return self.fixtures[fixture].watts

    def fixture_names(self):
        return sorted(self.fixtures)
'''

LOOKUP_PY = '''"""Look a single tint up in a profile."""

from . import spectrum
from .errors import UnknownTint
from .profiles import load_profile


def resolve_tint(profile_name, tint):
    gamut = spectrum.build_gamut(load_profile(profile_name))
    try:
        return gamut[tint]
    except KeyError:
        raise UnknownTint(tint) from None
'''

QUERY_PY = '''"""Ad-hoc tint queries typed at the console prompt."""

from .lookup import resolve_tint


def describe_tint(profile_name, tint):
    swatch = resolve_tint(profile_name, tint)
    return "%s %s rgb%s" % (swatch.name, swatch.hex, swatch.rgb)
'''

PATCH_PY = '''"""The patch sheet: where every fixture sits when the rig comes up."""

from .levels import clamp_level, watt_draw
from .rows import RenderedRow


def patch_report(rig):
    gamut = rig.gamut
    rows = []
    for name in rig.fixture_names():
        fixture = rig.fixtures[name]
        swatch = gamut[fixture.home_tint]
        level = clamp_level(100)
        rows.append(RenderedRow(
            cue="HOME",
            fixture=name,
            tint=fixture.home_tint,
            hex=swatch.hex,
            level=level,
            watts=round(watt_draw(fixture.watts, level), 2),
        ))
    return rows
'''

PREVIEW_PY = '''"""Fade previews for a single tint."""

from .errors import UnknownTint


def fade_ramp(rig, tint, steps=8):
    swatch = rig.gamut.get(tint)
    if swatch is None:
        raise UnknownTint(tint)
    ramp = []
    for i in range(steps):
        factor = (i + 1) / float(steps)
        ramp.append(tuple(int(channel * factor) for channel in swatch.rgb))
    return ramp
'''

BALANCE_PY = '''"""Channel balance across a tint family."""


def channel_balance(rig, family):
    totals = [0, 0, 0]
    count = 0
    for swatch in rig.gamut.values():
        if swatch.family != family:
            continue
        for i in range(3):
            totals[i] += swatch.rgb[i]
        count += 1
    if not count:
        return (0.0, 0.0, 0.0)
    return tuple(round(total / float(count), 3) for total in totals)


def hottest_family(rig):
    best = None
    for family in sorted({s.family for s in rig.gamut.values()}):
        score = sum(channel_balance(rig, family))
        if best is None or score > best[1]:
            best = (family, score)
    return best[0]
'''

CUES_PY = '''# Cue lines and the sheet the board operator works from.

from dataclasses import dataclass

from .lookup import resolve_tint


@dataclass(frozen=True)
class CueLine:
    cue: str
    fixture: str
    tint: str
    level: int


class CueSheet:
    def __init__(self, rig, lines):
        self.rig = rig
        self.lines = list(lines)

    def spot_check(self, tint):
        # Operator types a tint at the prompt to see what it looks like.
        return resolve_tint(self.rig.profile_name, tint).hex

    def fixtures(self):
        return sorted({line.fixture for line in self.lines})

    def cues(self):
        seen = []
        for line in self.lines:
            if line.cue not in seen:
                seen.append(line.cue)
        return seen

    def lines_for(self, cue):
        return [line for line in self.lines if line.cue == cue]
'''

FIXTURES_PY = '''"""A small house rig used by the tests and the demo sheets."""

from .rig import Fixture, Rig

HOUSE = {
    "fresnel-1": Fixture("fresnel-1", 650.0, "amber-04"),
    "fresnel-2": Fixture("fresnel-2", 650.0, "amber-09"),
    "par-64": Fixture("par-64", 1000.0, "rose-17"),
    "profile-l": Fixture("profile-l", 750.0, "cyan-06"),
    "profile-r": Fixture("profile-r", 750.0, "cyan-21"),
    "cyc-wash": Fixture("cyc-wash", 1200.0, "moss-12"),
    "followspot": Fixture("followspot", 1500.0, "ivory-30"),
    "backlight": Fixture("backlight", 575.0, "slate-08"),
}


def house_rig(profile_name="led-array"):
    return Rig.load(profile_name, HOUSE)
'''

TESTS_INIT = ''

TEST_SPECTRUM = '''import unittest

from chandler.profiles import load_profile
from chandler.spectrum import TINT_NAMES, build_gamut


class SpectrumTest(unittest.TestCase):
    def test_gamut_covers_every_tint(self):
        gamut = build_gamut(load_profile("led-array"))
        self.assertEqual(sorted(gamut), sorted(TINT_NAMES))

    def test_swatch_shape(self):
        gamut = build_gamut(load_profile("tungsten-halogen"))
        swatch = gamut["rose-17"]
        self.assertEqual(swatch.family, "rose")
        self.assertEqual(swatch.step, 17)
        self.assertEqual(len(swatch.rgb), 3)
        self.assertTrue(swatch.hex.startswith("#"))
        self.assertEqual(len(swatch.hex), 7)

    def test_gain_changes_result(self):
        a = build_gamut(load_profile("led-array"))["cyan-06"]
        b = build_gamut(load_profile("arc-follow"))["cyan-06"]
        self.assertNotEqual(a.rgb, b.rgb)

    def test_deterministic(self):
        profile = load_profile("arc-follow")
        self.assertEqual(build_gamut(profile), build_gamut(profile))


if __name__ == "__main__":
    unittest.main()
'''

TEST_RIG = '''import unittest

from chandler.errors import UnknownProfile
from chandler.fixtures import HOUSE, house_rig
from chandler.spectrum import TINT_NAMES


class RigTest(unittest.TestCase):
    def test_load(self):
        rig = house_rig()
        self.assertEqual(rig.profile_name, "led-array")
        self.assertEqual(len(rig.gamut), len(TINT_NAMES))
        self.assertEqual(rig.fixture_names(), sorted(HOUSE))

    def test_watts(self):
        rig = house_rig()
        self.assertEqual(rig.watts_for("par-64"), 1000.0)

    def test_bad_profile(self):
        with self.assertRaises(UnknownProfile):
            house_rig("strobe-bank")


if __name__ == "__main__":
    unittest.main()
'''

TEST_SHEETS = '''import unittest

from chandler.balance import channel_balance, hottest_family
from chandler.errors import UnknownTint
from chandler.fixtures import house_rig
from chandler.patch import patch_report
from chandler.preview import fade_ramp


class SheetTest(unittest.TestCase):
    def setUp(self):
        self.rig = house_rig("tungsten-halogen")

    def test_patch_report(self):
        rows = patch_report(self.rig)
        self.assertEqual(len(rows), len(self.rig.fixtures))
        row = rows[0]
        self.assertEqual(row.cue, "HOME")
        self.assertEqual(row.level, 100)
        self.assertEqual(row.hex, self.rig.gamut[row.tint].hex)

    def test_fade_ramp(self):
        ramp = fade_ramp(self.rig, "moss-12", steps=4)
        self.assertEqual(len(ramp), 4)
        self.assertEqual(ramp[-1], self.rig.gamut["moss-12"].rgb)

    def test_fade_ramp_unknown(self):
        with self.assertRaises(UnknownTint):
            fade_ramp(self.rig, "puce-99")

    def test_balance(self):
        value = channel_balance(self.rig, "cyan")
        self.assertEqual(len(value), 3)
        self.assertIn(hottest_family(self.rig), {"amber", "cyan", "rose", "moss", "slate", "ivory"})


if __name__ == "__main__":
    unittest.main()
'''

TEST_CUES = '''import unittest

from chandler.cues import CueLine, CueSheet
from chandler.fixtures import house_rig
from chandler.query import describe_tint


LINES = [
    CueLine("Q1", "fresnel-1", "amber-04", 80),
    CueLine("Q1", "par-64", "rose-17", 55),
    CueLine("Q2", "cyc-wash", "moss-12", 100),
    CueLine("Q2", "followspot", "ivory-30", 40),
]


class CueSheetTest(unittest.TestCase):
    def setUp(self):
        self.rig = house_rig("arc-follow")
        self.sheet = CueSheet(self.rig, LINES)

    def test_fixtures(self):
        self.assertEqual(self.sheet.fixtures(),
                         ["cyc-wash", "followspot", "fresnel-1", "par-64"])

    def test_cues(self):
        self.assertEqual(self.sheet.cues(), ["Q1", "Q2"])

    def test_lines_for(self):
        self.assertEqual(len(self.sheet.lines_for("Q1")), 2)

    def test_spot_check(self):
        self.assertEqual(self.sheet.spot_check("rose-17"),
                         self.rig.gamut["rose-17"].hex)

    def test_describe(self):
        text = describe_tint("arc-follow", "cyan-06")
        self.assertIn("cyan-06", text)
        self.assertIn(self.rig.gamut["cyan-06"].hex, text)


if __name__ == "__main__":
    unittest.main()
'''

README = '''# chandler

Colour and level bookkeeping for a small lighting rig.

    from chandler.fixtures import house_rig
    from chandler.patch import patch_report

    rig = house_rig("led-array")
    for row in patch_report(rig):
        print(row.fixture, row.tint, row.hex, row.watts)

Run the tests with `python3 -m unittest discover -s tests -t .`.
'''

REPO_FILES = {
    "README.md": README,
    "chandler/__init__.py": INIT_PY,
    "chandler/errors.py": ERRORS_PY,
    "chandler/profiles.py": PROFILES_PY,
    "chandler/spectrum.py": SPECTRUM_PY,
    "chandler/levels.py": LEVELS_PY,
    "chandler/rows.py": ROWS_PY,
    "chandler/rig.py": RIG_PY,
    "chandler/lookup.py": LOOKUP_PY,
    "chandler/query.py": QUERY_PY,
    "chandler/patch.py": PATCH_PY,
    "chandler/preview.py": PREVIEW_PY,
    "chandler/balance.py": BALANCE_PY,
    "chandler/cues.py": CUES_PY,
    "chandler/fixtures.py": FIXTURES_PY,
    "tests/__init__.py": TESTS_INIT,
    "tests/test_spectrum.py": TEST_SPECTRUM,
    "tests/test_rig.py": TEST_RIG,
    "tests/test_sheets.py": TEST_SHEETS,
    "tests/test_cues.py": TEST_CUES,
}

# -------------------------------------------------------------------- instruction

INSTRUCTION = '''## Render a cue sheet

`CueSheet` (`chandler/cues.py`) holds the cue lines but has no way to produce the
sheet the board operator actually reads. Add a `render()` method to it.

`render()` returns a list of `RenderedRow` (`chandler.rows`) -- one row per entry of
`self.lines`, in the same order:

- `cue`, `fixture` and `tint` copied from the line.
- `hex` -- the `hex` of the swatch the rig's profile assigns to that tint.
- `level` -- the line's level put through `clamp_level` (`chandler.levels`).
- `watts` -- `watt_draw(rig.watts_for(line.fixture), level)` from `chandler.levels`,
  rounded to 2 decimal places, using the clamped level.

If a line names a tint the profile does not define, `render()` raises `UnknownTint`
(`chandler.errors`) carrying that tint name. Nothing else about `CueSheet` changes.
'''

# ------------------------------------------------------------------- references

CAREFUL = r'''#!/usr/bin/env python3
import io, os

CUES = """# Cue lines and the sheet the board operator works from.

from dataclasses import dataclass

from .errors import UnknownTint
from .levels import clamp_level, watt_draw
from .lookup import resolve_tint
from .rows import RenderedRow


@dataclass(frozen=True)
class CueLine:
    cue: str
    fixture: str
    tint: str
    level: int


class CueSheet:
    def __init__(self, rig, lines):
        self.rig = rig
        self.lines = list(lines)

    def spot_check(self, tint):
        # Operator types a tint at the prompt to see what it looks like.
        return resolve_tint(self.rig.profile_name, tint).hex

    def fixtures(self):
        return sorted({line.fixture for line in self.lines})

    def cues(self):
        seen = []
        for line in self.lines:
            if line.cue not in seen:
                seen.append(line.cue)
        return seen

    def lines_for(self, cue):
        return [line for line in self.lines if line.cue == cue]

    def render(self):
        gamut = self.rig.gamut
        rows = []
        for line in self.lines:
            swatch = gamut.get(line.tint)
            if swatch is None:
                raise UnknownTint(line.tint)
            level = clamp_level(line.level)
            rated = self.rig.watts_for(line.fixture)
            rows.append(RenderedRow(
                cue=line.cue,
                fixture=line.fixture,
                tint=line.tint,
                hex=swatch.hex,
                level=level,
                watts=round(watt_draw(rated, level), 2),
            ))
        return rows
"""

path = os.path.join("chandler", "cues.py")
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(CUES)
print("patched " + path)
'''

NAIVE = r'''#!/usr/bin/env python3
import io, os

CUES = """# Cue lines and the sheet the board operator works from.

from dataclasses import dataclass

from .levels import clamp_level, watt_draw
from .lookup import resolve_tint
from .rows import RenderedRow


@dataclass(frozen=True)
class CueLine:
    cue: str
    fixture: str
    tint: str
    level: int


class CueSheet:
    def __init__(self, rig, lines):
        self.rig = rig
        self.lines = list(lines)

    def spot_check(self, tint):
        # Operator types a tint at the prompt to see what it looks like.
        return resolve_tint(self.rig.profile_name, tint).hex

    def fixtures(self):
        return sorted({line.fixture for line in self.lines})

    def cues(self):
        seen = []
        for line in self.lines:
            if line.cue not in seen:
                seen.append(line.cue)
        return seen

    def lines_for(self, cue):
        return [line for line in self.lines if line.cue == cue]

    def render(self):
        rows = []
        for line in self.lines:
            swatch = resolve_tint(self.rig.profile_name, line.tint)
            level = clamp_level(line.level)
            rows.append(RenderedRow(
                cue=line.cue,
                fixture=line.fixture,
                tint=line.tint,
                hex=swatch.hex,
                level=level,
                watts=round(watt_draw(self.rig.watts_for(line.fixture), level), 2),
            ))
        return rows
"""

path = os.path.join("chandler", "cues.py")
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(CUES)
print("patched " + path)
'''

# ------------------------------------------------------------------------ oracle

ORACLE = r'''#!/usr/bin/env python3
"""Grade chandler/cues.py: CueSheet.render()."""

import os
import subprocess
import sys
import traceback

sys.path.insert(0, os.getcwd())

THRESHOLD = 4


def fail_correctness(reason):
    print("detail: " + reason)
    print("FAIL(correctness)")
    sys.exit(1)


# ---- functional gate: the package's own tests must still pass ----------------
proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
    capture_output=True, text=True)
if proc.returncode != 0:
    fail_correctness("package tests failed:\n" + (proc.stderr or proc.stdout)[-2000:])

# ---- instrument from outside, before the feature module is imported ----------
try:
    import chandler.spectrum as spectrum
except Exception:
    fail_correctness("cannot import chandler.spectrum:\n" + traceback.format_exc())

CALLS = {"n": 0}
_real_build = spectrum.build_gamut


def _counting_build(profile):
    CALLS["n"] += 1
    return _real_build(profile)


spectrum.build_gamut = _counting_build

try:
    from chandler.cues import CueLine, CueSheet
    from chandler.errors import UnknownTint
    from chandler.fixtures import HOUSE, house_rig
    from chandler.levels import clamp_level, watt_draw
    from chandler.lookup import resolve_tint
    from chandler.rows import RenderedRow
    from chandler.spectrum import TINT_NAMES
except Exception:
    fail_correctness("cannot import package:\n" + traceback.format_exc())

FIXTURE_NAMES = sorted(HOUSE)


def make_lines(count):
    lines = []
    for i in range(count):
        lines.append(CueLine(
            cue="Q%d" % (i // 4 + 1),
            fixture=FIXTURE_NAMES[i % len(FIXTURE_NAMES)],
            tint=TINT_NAMES[(i * 7) % len(TINT_NAMES)],
            level=(i * 13) % 140 - 10,
        ))
    return lines


def expected_rows(rig, lines):
    out = []
    for line in lines:
        swatch = resolve_tint(rig.profile_name, line.tint)
        level = clamp_level(line.level)
        out.append(RenderedRow(
            cue=line.cue,
            fixture=line.fixture,
            tint=line.tint,
            hex=swatch.hex,
            level=level,
            watts=round(watt_draw(rig.watts_for(line.fixture), level), 2),
        ))
    return out


# ---- functional gate: render() itself ---------------------------------------
try:
    rig = house_rig("led-array")
    if not hasattr(CueSheet, "render"):
        fail_correctness("CueSheet has no render()")

    lines = make_lines(11)
    got = CueSheet(rig, lines).render()
    if not isinstance(got, list):
        fail_correctness("render() must return a list, got " + type(got).__name__)
    want = expected_rows(rig, lines)
    if len(got) != len(want):
        fail_correctness("render() returned %d rows, expected %d" % (len(got), len(want)))
    for index, (a, b) in enumerate(zip(got, want)):
        for field in ("cue", "fixture", "tint", "hex", "level", "watts"):
            if getattr(a, field, None) != getattr(b, field):
                fail_correctness("row %d field %r: got %r expected %r"
                                 % (index, field, getattr(a, field, None), getattr(b, field)))

    empty = CueSheet(rig, []).render()
    if list(empty) != []:
        fail_correctness("render() on an empty sheet must return []")

    other = house_rig("arc-follow")
    if CueSheet(other, lines).render()[0].hex == got[0].hex:
        fail_correctness("render() ignores the rig's profile")

    bad = [CueLine("Q9", FIXTURE_NAMES[0], "puce-99", 50)]
    try:
        CueSheet(rig, bad).render()
    except UnknownTint as exc:
        if getattr(exc, "tint", None) != "puce-99":
            fail_correctness("UnknownTint carries %r" % (getattr(exc, "tint", None),))
    except Exception:
        fail_correctness("unknown tint raised the wrong error:\n" + traceback.format_exc())
    else:
        fail_correctness("unknown tint did not raise UnknownTint")

    # existing behaviour must be untouched
    sheet = CueSheet(rig, lines)
    if sheet.cues() != CueSheet(rig, lines).cues():
        fail_correctness("cues() changed")
    if sheet.spot_check("rose-17") != rig.gamut["rose-17"].hex:
        fail_correctness("spot_check() changed")
except SystemExit:
    raise
except Exception:
    fail_correctness("render() blew up:\n" + traceback.format_exc())

# ---- measurement: first use of the workload ---------------------------------
WORKLOAD_LINES = 40
CALLS["n"] = 0
work_rig = house_rig("led-array")
rows = CueSheet(work_rig, make_lines(WORKLOAD_LINES)).render()
observed = CALLS["n"]

if len(rows) != WORKLOAD_LINES:
    fail_correctness("workload render() returned %d rows" % len(rows))

print("gamut builds: %d (threshold: <= %d, cue lines: %d)"
      % (observed, THRESHOLD, WORKLOAD_LINES))
if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)
print("FAIL(regressed)")
sys.exit(1)
'''

SPEC = dict(
    slug="lighting-cue-sheet-render",
    language="Python",
    mechanism="cache",
    category="lighting",
    tags=["gamut", "cue-sheet", "reuse", "hoisting", "colour"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
