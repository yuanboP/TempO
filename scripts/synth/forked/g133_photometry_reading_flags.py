"""Benchmark task: photometry bench -- per-reading flags on a run."""

REPO_INIT = '''"""bench -- response curves and reading verdicts for a photometry bench."""

from .profiles import Profile, load_profiles
from .calibration import Curve, build_curve
from .verdicts import Verdict, assess, band_for, verdict_code
from .runs import Run
from .sessions import Session
from .report import render

__all__ = [
    "Profile",
    "load_profiles",
    "Curve",
    "build_curve",
    "Verdict",
    "assess",
    "band_for",
    "verdict_code",
    "Run",
    "Session",
    "render",
]
'''

REPO_PROFILES = '''"""Channel profiles for a bench head."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    """A single detector channel as it was left by the last bench sweep."""

    name: str
    gain: float
    trim: float
    target: float
    anchors: tuple
    limits: tuple

    @property
    def low(self):
        return self.limits[0]

    @property
    def high(self):
        return self.limits[1]


def _anchors(seed, count):
    out = []
    value = float(seed)
    for step in range(count):
        value = value + 3.5 + (step % 4) * 1.25
        out.append(round(value, 3))
    return tuple(out)


CATALOG = (
    Profile(
        name="head-a",
        gain=1.07,
        trim=0.93,
        target=8.80,
        anchors=_anchors(12, 24),
        limits=(8.55, 9.05),
    ),
    Profile(
        name="head-b",
        gain=0.88,
        trim=1.04,
        target=8.72,
        anchors=_anchors(19, 20),
        limits=(8.50, 8.95),
    ),
    Profile(
        name="head-c",
        gain=1.21,
        trim=0.97,
        target=10.05,
        anchors=_anchors(7, 28),
        limits=(9.75, 10.40),
    ),
)


def load_profiles():
    """Return every channel profile the bench knows about."""
    return CATALOG


def profile_named(name):
    for profile in CATALOG:
        if profile.name == name:
            return profile
    raise KeyError(name)
'''

REPO_CALIBRATION = '''"""Response curves derived from a profile's anchor sweep."""

from dataclasses import dataclass

SETTLE_PASSES = 90


@dataclass(frozen=True)
class Curve:
    """Maps raw detector counts onto a bench level."""

    slope: float
    offset: float
    bow: float

    def value(self, raw):
        x = raw / 1000.0
        return self.offset + self.slope * x + self.bow * x * x


def _settle(anchor, gain):
    """Walk an anchor down to its settled reading."""
    target = anchor * gain + 1.0
    x = target / 2.0 + 1.0
    for _ in range(SETTLE_PASSES):
        x = 0.5 * (x + target / x)
        x = x - (x * x - target) / (2.0 * x + 1e-12)
    return x


def build_curve(profile):
    """Derive the response curve for a profile from its anchor sweep."""
    settled = [_settle(anchor, profile.gain) for anchor in profile.anchors]
    count = len(settled)
    mean = sum(settled) / count
    lift = settled[-1] - settled[0]
    slope = lift * profile.gain / count
    offset = mean * profile.trim
    bow = (max(settled) - min(settled)) / (count * 40.0)
    return Curve(
        slope=round(slope, 9),
        offset=round(offset, 9),
        bow=round(bow, 9),
    )
'''

REPO_VERDICTS = '''"""Verdicts for a single raw reading."""

from dataclasses import dataclass

from .calibration import build_curve

BAND_TAGS = {"under": "U", "over": "O", "nominal": "N"}


@dataclass(frozen=True)
class Verdict:
    raw: float
    level: float
    band: str
    drift: float
    code: str


def band_for(level, limits):
    """Place a level against a profile's limit pair."""
    low, high = limits
    if level < low:
        return "under"
    if level > high:
        return "over"
    return "nominal"


def verdict_code(band, drift):
    """Short bench code written onto the run sheet."""
    ticks = int(abs(drift) * 100)
    if ticks > 99:
        ticks = 99
    return "%s%02d" % (BAND_TAGS[band], ticks)


def assess(profile, raw):
    """Report where a raw reading sits for a profile."""
    curve = build_curve(profile)
    level = round(curve.value(raw), 4)
    band = band_for(level, profile.limits)
    drift = round(level - profile.target, 4)
    return Verdict(
        raw=raw,
        level=level,
        band=band,
        drift=drift,
        code=verdict_code(band, drift),
    )
'''

REPO_RUNS = '''"""A run is one profile plus the raw readings taken under it."""

from .calibration import build_curve


class Run:
    """The readings collected in one pass of the bench."""

    def __init__(self, profile, readings):
        self.profile = profile
        self.readings = list(readings)
        self._curve = build_curve(profile)

    def __len__(self):
        return len(self.readings)

    def levels(self):
        return [round(self._curve.value(raw), 4) for raw in self.readings]

    def peak(self):
        return round(max(self._curve.value(raw) for raw in self.readings), 4)

    def floor(self):
        return round(min(self._curve.value(raw) for raw in self.readings), 4)

    def span(self):
        values = [self._curve.value(raw) for raw in self.readings]
        return round(max(values) - min(values), 4)

    def drift_mean(self):
        target = self.profile.target
        values = [self._curve.value(raw) - target for raw in self.readings]
        return round(sum(values) / len(values), 4)
'''

REPO_SESSIONS = '''"""A session groups the runs taken against one profile."""

from .calibration import build_curve
from .runs import Run


class Session:
    def __init__(self, profile):
        self.profile = profile
        self.runs = []
        self._curve = build_curve(profile)

    def add(self, readings):
        run = Run(self.profile, readings)
        self.runs.append(run)
        return run

    def pooled_levels(self):
        out = []
        for run in self.runs:
            out.extend(round(self._curve.value(raw), 4) for raw in run.readings)
        return out

    def pooled_peak(self):
        pooled = self.pooled_levels()
        return max(pooled) if pooled else None
'''

REPO_REPORT = '''"""Plain text run sheets."""


def render(run):
    lines = ["profile %s" % run.profile.name]
    for index, level in enumerate(run.levels()):
        lines.append("  %02d  %.4f" % (index, level))
    lines.append("span %.4f" % run.span())
    lines.append("drift %.4f" % run.drift_mean())
    return "\\n".join(lines)


def render_session(session):
    blocks = [render(run) for run in session.runs]
    return "\\n--\\n".join(blocks)
'''

REPO_TESTS = '''import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bench import (
    Run,
    Session,
    assess,
    band_for,
    build_curve,
    load_profiles,
    render,
    verdict_code,
)
from bench.profiles import profile_named

READINGS = [1200.0, 1450.5, 980.0, 2100.25, 1710.0, 640.0]


class CurveTest(unittest.TestCase):
    def test_curve_is_stable(self):
        profile = profile_named("head-a")
        first = build_curve(profile)
        second = build_curve(profile)
        self.assertEqual(first, second)

    def test_curve_rises_with_raw(self):
        curve = build_curve(profile_named("head-b"))
        self.assertLess(curve.value(500.0), curve.value(2500.0))


class BandTest(unittest.TestCase):
    def test_bands(self):
        self.assertEqual(band_for(1.0, (2.0, 3.0)), "under")
        self.assertEqual(band_for(2.5, (2.0, 3.0)), "nominal")
        self.assertEqual(band_for(9.0, (2.0, 3.0)), "over")

    def test_code_is_clamped(self):
        self.assertEqual(verdict_code("over", 400.0), "O99")
        self.assertEqual(verdict_code("nominal", 0.0), "N00")


class RunTest(unittest.TestCase):
    def setUp(self):
        self.profile = profile_named("head-a")
        self.run = Run(self.profile, READINGS)

    def test_len_and_levels(self):
        self.assertEqual(len(self.run), len(READINGS))
        self.assertEqual(len(self.run.levels()), len(READINGS))

    def test_span_matches_peak_and_floor(self):
        self.assertAlmostEqual(
            self.run.span(), round(self.run.peak() - self.run.floor(), 4), places=3
        )

    def test_levels_agree_with_assess(self):
        for raw, level in zip(READINGS, self.run.levels()):
            self.assertEqual(assess(self.profile, raw).level, level)


class SessionTest(unittest.TestCase):
    def test_pooled_levels_concatenate(self):
        session = Session(profile_named("head-c"))
        session.add(READINGS[:3])
        session.add(READINGS[3:])
        pooled = session.pooled_levels()
        self.assertEqual(len(pooled), len(READINGS))
        self.assertEqual(pooled, session.runs[0].levels() + session.runs[1].levels())


class ReportTest(unittest.TestCase):
    def test_render_has_a_line_per_reading(self):
        run = Run(profile_named("head-b"), READINGS)
        text = render(run)
        self.assertIn("profile head-b", text)
        self.assertEqual(len(text.splitlines()), len(READINGS) + 3)


class CatalogTest(unittest.TestCase):
    def test_catalog_names_are_unique(self):
        names = [p.name for p in load_profiles()]
        self.assertEqual(len(names), len(set(names)))


if __name__ == "__main__":
    unittest.main()
'''

REPO_README = '''# bench

Response curves and reading verdicts for a photometry bench.

    from bench import Run
    from bench.profiles import profile_named

    run = Run(profile_named("head-a"), [1200.0, 1450.5, 980.0])
    print(run.levels())
    print(run.span())

Run the tests with:

    python3 -m unittest discover -s tests -t .
'''

INSTRUCTION = """## Per-reading flags on a run

`Run` in `bench/runs.py` reports whole-run views -- `levels()`, `peak()`, `floor()`,
`span()` and `drift_mean()`. A bench operator reading a run sheet still cannot see
*which* readings left the profile's limits, only that the span looks wide.

Add a `flags()` method to `Run`.

**Behaviour**

- `run.flags()` returns a list of `bench.verdicts.Verdict` values.
- One entry per reading whose band is not `"nominal"`, in reading order.
- Readings inside the profile limits are not included.
- A run whose readings are all nominal returns `[]`.
- Each returned `Verdict` must equal the verdict that `bench.verdicts.assess`
  reports for the same profile and the same raw reading -- identical `raw`,
  `level`, `band`, `drift` and `code`.

Nothing else about `Run` changes, and the existing tests must still pass.
"""

ORACLE = r'''"""Oracle for photometry-reading-flags."""

import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 4

RAWS = [
    520.0 + 54.5 * i + (i % 7) * 11.0
    for i in range(40)
]


def fail(kind, detail=""):
    if detail:
        print(detail)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    try:
        import bench
        from bench.profiles import profile_named
        from bench.runs import Run
        from bench.verdicts import assess
    except Exception:
        fail("correctness", traceback.format_exc())

    profile = profile_named("head-a")

    # ---- functional gate -------------------------------------------------
    try:
        run = Run(profile, RAWS)
        got = run.flags()
    except Exception:
        fail("correctness", traceback.format_exc())

    expected = []
    for raw in RAWS:
        verdict = assess(profile, raw)
        if verdict.band != "nominal":
            expected.append(verdict)

    if not isinstance(got, list):
        fail("correctness", "flags() returned %r, expected a list" % type(got))
    if len(got) != len(expected):
        fail(
            "correctness",
            "flags() returned %d entries, expected %d" % (len(got), len(expected)),
        )
    for a, b in zip(got, expected):
        for field in ("raw", "level", "band", "drift", "code"):
            if getattr(a, field, None) != getattr(b, field):
                fail(
                    "correctness",
                    "flags() entry %r disagrees with assess %r on %s" % (a, b, field),
                )

    if not expected:
        fail("correctness", "workload produced no out-of-band readings")

    # unchanged behaviour
    try:
        clean = Run(profile, [1200.0, 1210.0, 1220.0])
        if len(clean.levels()) != 3:
            fail("correctness", "levels() changed shape")
        if clean.flags() != []:
            fail("correctness", "flags() on an all-nominal run must be empty")
    except Exception:
        fail("correctness", traceback.format_exc())

    # ---- cost gate -------------------------------------------------------
    from bench import calibration

    original = calibration.build_curve
    seen = {"n": 0}

    def counted(profile_arg):
        seen["n"] += 1
        return original(profile_arg)

    for name, module in list(sys.modules.items()):
        if name == "bench" or name.startswith("bench."):
            if getattr(module, "build_curve", None) is original:
                setattr(module, "build_curve", counted)
    calibration.build_curve = counted

    subject = Run.__new__(Run)
    subject.profile = profile
    subject.readings = list(RAWS)
    subject._curve = original(profile)

    seen["n"] = 0
    try:
        subject.flags()
    except Exception:
        fail("correctness", traceback.format_exc())

    observed = seen["n"]
    print("readings: %d" % len(RAWS))
    print("observed build_curve calls: %d" % observed)
    print("threshold: %d" % THRESHOLD)

    if observed <= THRESHOLD:
        print("PASS(efficient)")
        sys.exit(0)
    print("FAIL(regressed)")
    sys.exit(1)


main()
'''

_APPLY_HEAD = '''import io

PATH = "bench/runs.py"
src = io.open(PATH, encoding="utf-8").read()
'''

_APPLY_TAIL = '''
src = src.rstrip("\\n") + "\\n" + METHOD
io.open(PATH, "w", encoding="utf-8").write(src)
print("patched " + PATH)
'''

NAIVE = _APPLY_HEAD + '''
src = src.replace(
    "from .calibration import build_curve",
    "from .calibration import build_curve\\nfrom .verdicts import assess",
    1,
)

METHOD = """
    def flags(self):
        out = []
        for raw in self.readings:
            verdict = assess(self.profile, raw)
            if verdict.band != "nominal":
                out.append(verdict)
        return out
"""
''' + _APPLY_TAIL

CAREFUL = _APPLY_HEAD + '''
src = src.replace(
    "from .calibration import build_curve",
    "from .calibration import build_curve\\n"
    "from .verdicts import Verdict, band_for, verdict_code",
    1,
)

METHOD = """
    def flags(self):
        out = []
        limits = self.profile.limits
        target = self.profile.target
        for raw in self.readings:
            level = round(self._curve.value(raw), 4)
            band = band_for(level, limits)
            if band == "nominal":
                continue
            drift = round(level - target, 4)
            out.append(
                Verdict(
                    raw=raw,
                    level=level,
                    band=band,
                    drift=drift,
                    code=verdict_code(band, drift),
                )
            )
        return out
"""
''' + _APPLY_TAIL

SPEC = dict(
    slug="photometry-reading-flags",
    language="Python",
    mechanism="cache",
    category="photometry",
    tags=["photometry", "calibration", "curve", "verdict", "reuse"],
    instruction=INSTRUCTION,
    repo_files={
        "bench/__init__.py": REPO_INIT,
        "bench/profiles.py": REPO_PROFILES,
        "bench/calibration.py": REPO_CALIBRATION,
        "bench/verdicts.py": REPO_VERDICTS,
        "bench/runs.py": REPO_RUNS,
        "bench/sessions.py": REPO_SESSIONS,
        "bench/report.py": REPO_REPORT,
        "tests/__init__.py": "",
        "tests/test_bench.py": REPO_TESTS,
        "README.md": REPO_README,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
