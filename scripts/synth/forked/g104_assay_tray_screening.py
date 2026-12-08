"""Benchmark task: assaylab -- screen a tray of samples in one call.

Forked contract (from a Session-pools-connections regression): an expensive
setup cost is paid once per Bench and reused across every sample that Bench
touches; the plausible implementation of the new batch entry point reaches the
per-sample convenience helper and pays that cost once per sample instead.
"""

# --------------------------------------------------------------------------
# repository files (PRE-change)
# --------------------------------------------------------------------------

INIT_PY = r'''"""assaylab -- bench-side screening for reagent assay panels."""

from .samples import Sample, Reading, parse_sample
from .profiles import Profile, DEFAULT_PROFILE, offset_for
from .channels import Channel, ChannelNotReady
from .bench import Bench
from .panels import run_panel, panel_summary, compare_lots, replicate_series
from .screening import Result, ScreenReport, screen_one, DEFAULT_THRESHOLD
from .api import measure_one, describe_sample

__all__ = [
    "Sample",
    "Reading",
    "parse_sample",
    "Profile",
    "DEFAULT_PROFILE",
    "offset_for",
    "Channel",
    "ChannelNotReady",
    "Bench",
    "run_panel",
    "panel_summary",
    "compare_lots",
    "replicate_series",
    "Result",
    "ScreenReport",
    "screen_one",
    "DEFAULT_THRESHOLD",
    "measure_one",
    "describe_sample",
]
'''

SAMPLES_PY = r'''"""Sample records and the readings taken from them."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    """A tube on the tray."""

    code: str
    family: str
    signal: float
    dilution: float = 1.0


@dataclass(frozen=True)
class Reading:
    """A value taken off a calibrated channel."""

    code: str
    family: str
    value: float


def parse_sample(row):
    """Parse one ``code,family,signal[,dilution]`` line from a tray manifest."""
    parts = [part.strip() for part in row.split(",")]
    if len(parts) == 3:
        parts.append("1.0")
    if len(parts) != 4:
        raise ValueError("malformed tray row: %r" % (row,))
    return Sample(parts[0], parts[1], float(parts[2]), float(parts[3]))
'''

PROFILES_PY = r'''"""Instrument profiles and per-family baselines."""

from dataclasses import dataclass

FAMILY_OFFSET = {
    "lipid": 0.4,
    "protein": 1.1,
    "salt": -0.2,
    "sugar": 0.7,
}


@dataclass(frozen=True)
class Profile:
    """How finely a channel is swept when it is brought up."""

    name: str
    span: float = 40.0
    points: int = 480
    gain: float = 1.35


DEFAULT_PROFILE = Profile("standard")
FINE_PROFILE = Profile("fine", span=40.0, points=960, gain=1.35)


def offset_for(family):
    try:
        return FAMILY_OFFSET[family]
    except KeyError:
        raise KeyError("unknown reagent family: %r" % (family,))
'''

CHANNELS_PY = r'''"""Channels: one per reagent family, swept before it can be read."""

from .profiles import offset_for


class ChannelNotReady(RuntimeError):
    """Raised when a channel is read before its curve exists."""


def _response(x, family, profile):
    return profile.gain * x + offset_for(family) + 0.004 * x * x


def _interpolate(curve, x):
    if x <= curve[0][0]:
        return curve[0][1]
    if x >= curve[-1][0]:
        return curve[-1][1]
    lo, hi = 0, len(curve) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if curve[mid][0] <= x:
            lo = mid
        else:
            hi = mid
    x0, y0 = curve[lo]
    x1, y1 = curve[hi]
    if x1 == x0:
        return y0
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


class Channel:
    """A single reagent-family channel."""

    def __init__(self, family, profile):
        self.family = family
        self.profile = profile
        self._curve = None

    def calibrate(self):
        step = self.profile.span / self.profile.points
        curve = []
        x = 0.0
        for _ in range(self.profile.points + 1):
            curve.append((x, _response(x, self.family, self.profile)))
            x += step
        self._curve = tuple(curve)
        return self

    @property
    def ready(self):
        return self._curve is not None

    def read(self, sample):
        if self._curve is None:
            raise ChannelNotReady("channel %r has no curve" % (self.family,))
        return _interpolate(self._curve, sample.signal * sample.dilution)

    def __repr__(self):
        state = "ready" if self.ready else "cold"
        return "<Channel %s %s>" % (self.family, state)
'''

BENCH_PY = r'''"""The bench: channels in front of you, one per family you have touched."""

from .channels import Channel
from .profiles import DEFAULT_PROFILE
from .samples import Reading


class Bench:
    """Holds the channels a run needs."""

    def __init__(self, profile=None):
        self.profile = profile or DEFAULT_PROFILE
        self._channels = {}

    def channel_for(self, family):
        channel = self._channels.get(family)
        if channel is None:
            channel = Channel(family, self.profile).calibrate()
            self._channels[family] = channel
        return channel

    def measure(self, sample):
        channel = self.channel_for(sample.family)
        return Reading(sample.code, sample.family, channel.read(sample))

    def families(self):
        return sorted(self._channels)

    def release(self):
        self._channels.clear()

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self.release()
        return False

    def __repr__(self):
        return "<Bench %s [%s]>" % (self.profile.name, ", ".join(self.families()))
'''

PANELS_PY = r'''"""Panel-level runs: a tray, a lot comparison, a dilution series."""

from .samples import Sample


def run_panel(bench, samples):
    """Read every sample on the tray."""
    return [bench.measure(sample) for sample in samples]


def panel_summary(readings):
    if not readings:
        return {"count": 0, "mean": 0.0, "peak": 0.0}
    values = [reading.value for reading in readings]
    return {
        "count": len(values),
        "mean": sum(values) / len(values),
        "peak": max(values),
    }


def compare_lots(bench, lots):
    """Summarise each lot of samples, keyed by lot name."""
    out = {}
    for lot in sorted(lots):
        out[lot] = panel_summary(run_panel(bench, lots[lot]))
    return out


def replicate_series(bench, sample, dilutions):
    """Re-read one sample across a dilution series."""
    return [
        bench.measure(Sample(sample.code, sample.family, sample.signal, dilution))
        for dilution in dilutions
    ]


def families_touched(bench):
    return bench.families()
'''

API_PY = r'''"""Small helpers for one-off work from the console."""

from .bench import Bench


def measure_one(sample):
    """Take a single reading for one sample."""
    with Bench() as bench:
        return bench.measure(sample)


def describe_sample(sample):
    reading = measure_one(sample)
    return "%s/%s -> %.3f" % (reading.code, reading.family, reading.value)
'''

SCREENING_PY = r'''"""Screening: turn readings into flagged / clear verdicts."""

from dataclasses import dataclass

from .api import measure_one

DEFAULT_THRESHOLD = 12.0


@dataclass(frozen=True)
class Result:
    code: str
    family: str
    value: float
    flagged: bool


@dataclass(frozen=True)
class ScreenReport:
    results: tuple

    @property
    def flagged(self):
        return tuple(result for result in self.results if result.flagged)

    @property
    def clear(self):
        return tuple(result for result in self.results if not result.flagged)

    @property
    def total(self):
        return len(self.results)


def _verdict(reading, threshold):
    return Result(
        reading.code,
        reading.family,
        reading.value,
        reading.value >= threshold,
    )


def screen_one(sample, threshold=DEFAULT_THRESHOLD):
    """Screen a single sample."""
    return _verdict(measure_one(sample), threshold)
'''

TESTS_INIT = ""

TEST_CHANNELS = r'''import unittest

from assaylab.channels import Channel, ChannelNotReady
from assaylab.profiles import DEFAULT_PROFILE
from assaylab.samples import Sample


class ChannelTests(unittest.TestCase):
    def test_cold_channel_refuses_to_read(self):
        channel = Channel("lipid", DEFAULT_PROFILE)
        self.assertFalse(channel.ready)
        with self.assertRaises(ChannelNotReady):
            channel.read(Sample("A", "lipid", 3.0))

    def test_calibrated_channel_reads(self):
        channel = Channel("lipid", DEFAULT_PROFILE).calibrate()
        self.assertTrue(channel.ready)
        value = channel.read(Sample("A", "lipid", 4.0))
        self.assertAlmostEqual(value, 1.35 * 4.0 + 0.4 + 0.004 * 16.0, places=3)

    def test_unknown_family_rejected(self):
        with self.assertRaises(KeyError):
            Channel("plasma", DEFAULT_PROFILE).calibrate()

    def test_signal_is_clamped_to_span(self):
        channel = Channel("salt", DEFAULT_PROFILE).calibrate()
        high = channel.read(Sample("B", "salt", 400.0))
        edge = channel.read(Sample("B", "salt", 40.0))
        self.assertAlmostEqual(high, edge, places=6)


if __name__ == "__main__":
    unittest.main()
'''

TEST_BENCH = r'''import unittest

from assaylab.bench import Bench
from assaylab.samples import Sample


class BenchTests(unittest.TestCase):
    def test_measure_returns_reading(self):
        bench = Bench()
        reading = bench.measure(Sample("A1", "protein", 5.0))
        self.assertEqual(reading.code, "A1")
        self.assertEqual(reading.family, "protein")
        self.assertGreater(reading.value, 0.0)

    def test_same_family_gives_same_channel(self):
        bench = Bench()
        first = bench.channel_for("salt")
        second = bench.channel_for("salt")
        self.assertIs(first, second)

    def test_families_tracks_what_was_touched(self):
        bench = Bench()
        bench.measure(Sample("A1", "protein", 5.0))
        bench.measure(Sample("A2", "lipid", 5.0))
        bench.measure(Sample("A3", "protein", 6.0))
        self.assertEqual(bench.families(), ["lipid", "protein"])

    def test_release_clears_the_bench(self):
        with Bench() as bench:
            bench.measure(Sample("A1", "sugar", 2.0))
            self.assertEqual(bench.families(), ["sugar"])
        self.assertEqual(bench.families(), [])


if __name__ == "__main__":
    unittest.main()
'''

TEST_PANELS = r'''import unittest

from assaylab.bench import Bench
from assaylab.panels import (
    compare_lots,
    families_touched,
    panel_summary,
    replicate_series,
    run_panel,
)
from assaylab.samples import Sample


TRAY = [
    Sample("A1", "lipid", 3.0),
    Sample("A2", "protein", 6.0),
    Sample("A3", "lipid", 9.0),
]


class PanelTests(unittest.TestCase):
    def test_run_panel_keeps_order(self):
        bench = Bench()
        readings = run_panel(bench, TRAY)
        self.assertEqual([r.code for r in readings], ["A1", "A2", "A3"])

    def test_summary_of_empty_panel(self):
        self.assertEqual(panel_summary([]), {"count": 0, "mean": 0.0, "peak": 0.0})

    def test_summary_values(self):
        bench = Bench()
        summary = panel_summary(run_panel(bench, TRAY))
        self.assertEqual(summary["count"], 3)
        self.assertGreaterEqual(summary["peak"], summary["mean"])

    def test_compare_lots(self):
        bench = Bench()
        out = compare_lots(bench, {"L2": TRAY[:2], "L1": TRAY})
        self.assertEqual(sorted(out), ["L1", "L2"])
        self.assertEqual(out["L1"]["count"], 3)
        self.assertEqual(families_touched(bench), ["lipid", "protein"])

    def test_replicate_series_scales_with_dilution(self):
        bench = Bench()
        series = replicate_series(bench, TRAY[0], [1.0, 2.0, 3.0])
        values = [reading.value for reading in series]
        self.assertEqual(values, sorted(values))


if __name__ == "__main__":
    unittest.main()
'''

TEST_SCREENING = r'''import unittest

from assaylab.api import describe_sample, measure_one
from assaylab.samples import Sample, parse_sample
from assaylab.screening import DEFAULT_THRESHOLD, ScreenReport, screen_one


class ScreeningTests(unittest.TestCase):
    def test_screen_one_flags_high_signal(self):
        result = screen_one(Sample("A1", "protein", 20.0))
        self.assertTrue(result.flagged)

    def test_screen_one_clears_low_signal(self):
        result = screen_one(Sample("A2", "salt", 1.0))
        self.assertFalse(result.flagged)

    def test_threshold_is_inclusive(self):
        sample = Sample("A3", "lipid", 5.0)
        value = measure_one(sample).value
        self.assertTrue(screen_one(sample, value).flagged)

    def test_default_threshold_is_used(self):
        sample = Sample("A4", "lipid", 8.0)
        self.assertEqual(
            screen_one(sample).flagged,
            screen_one(sample, DEFAULT_THRESHOLD).flagged,
        )

    def test_report_partitions_results(self):
        low = screen_one(Sample("A5", "salt", 1.0))
        high = screen_one(Sample("A6", "protein", 20.0))
        report = ScreenReport((low, high))
        self.assertEqual(report.total, 2)
        self.assertEqual(report.flagged, (high,))
        self.assertEqual(report.clear, (low,))

    def test_describe_sample(self):
        text = describe_sample(parse_sample("A7, lipid, 4.0"))
        self.assertTrue(text.startswith("A7/lipid -> "))


if __name__ == "__main__":
    unittest.main()
'''

README = r'''# assaylab

Bench-side screening for reagent assay panels.

    from assaylab import Bench, Sample, run_panel

    bench = Bench()
    readings = run_panel(bench, [Sample("A1", "lipid", 3.0)])

Run the tests with:

    python3 -m unittest discover
'''

REPO_FILES = {
    "assaylab/__init__.py": INIT_PY,
    "assaylab/samples.py": SAMPLES_PY,
    "assaylab/profiles.py": PROFILES_PY,
    "assaylab/channels.py": CHANNELS_PY,
    "assaylab/bench.py": BENCH_PY,
    "assaylab/panels.py": PANELS_PY,
    "assaylab/api.py": API_PY,
    "assaylab/screening.py": SCREENING_PY,
    "tests/__init__.py": TESTS_INIT,
    "tests/test_channels.py": TEST_CHANNELS,
    "tests/test_bench.py": TEST_BENCH,
    "tests/test_panels.py": TEST_PANELS,
    "tests/test_screening.py": TEST_SCREENING,
    "README.md": README,
}

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = r'''## Screen a whole tray in one call

`assaylab.screening` can screen a single sample today (`screen_one`). Tray
handoffs arrive as a list of tubes and the lab leads want one report back for
the whole tray instead of stitching single verdicts together themselves.

Add `screen_batch` to `assaylab/screening.py`.

Behaviour:

- `screen_batch(samples, threshold=DEFAULT_THRESHOLD)`.
- `samples` is any iterable of `Sample` (a list, a generator, anything) and is
  consumed once.
- Returns a `ScreenReport` whose `results` is a tuple of `Result`, one per
  sample, in the order the samples were handed over.
- Each `Result` carries the sample's code, its family, the measured value, and
  `flagged` set when that value is at or above `threshold` -- the same verdict
  `screen_one` reaches for the same sample and the same threshold.
- `threshold` may be given positionally or by keyword and defaults to
  `DEFAULT_THRESHOLD`.
- An empty iterable yields a report with `total == 0`, no flagged results and
  no clear results.

The existing test suite must keep passing.
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r"""import sys

sys.path.insert(0, ".")

FAMILIES = ("lipid", "protein", "salt")


def tray(n):
    from assaylab.samples import Sample

    out = []
    for i in range(n):
        out.append(
            Sample(
                "S%03d" % i,
                FAMILIES[i % len(FAMILIES)],
                3.0 + (i % 7) * 1.5,
                1.0 + (i % 3) * 0.25,
            )
        )
    return out


def fail(kind, detail):
    print("detail: " + detail)
    print("FAIL(%s)" % kind)
    sys.exit(0)


try:
    import assaylab.channels as channels
    import assaylab.screening as screening
    from assaylab.bench import Bench
    from assaylab.screening import DEFAULT_THRESHOLD, Result, ScreenReport
except Exception as exc:
    fail("correctness", "import failed: %r" % (exc,))

if not hasattr(screening, "screen_batch"):
    fail("correctness", "assaylab.screening.screen_batch is missing")

screen_batch = screening.screen_batch

samples = tray(24)

reference = []
with Bench() as bench:
    for sample in samples:
        reading = bench.measure(sample)
        reference.append((sample.code, sample.family, reading.value))

flagged_default = sum(1 for _, _, v in reference if v >= DEFAULT_THRESHOLD)
if flagged_default == 0 or flagged_default == len(reference):
    fail("correctness", "fixture does not straddle the default threshold")

try:
    report = screen_batch(samples)
except Exception as exc:
    fail("correctness", "screen_batch raised: %r" % (exc,))

if not isinstance(report, ScreenReport):
    fail("correctness", "screen_batch must return a ScreenReport")
if not isinstance(report.results, tuple):
    fail("correctness", "ScreenReport.results must be a tuple")
if report.total != len(reference):
    fail("correctness", "expected %d results, got %d" % (len(reference), report.total))

for got, (code, family, value) in zip(report.results, reference):
    if not isinstance(got, Result):
        fail("correctness", "results must contain Result objects")
    if got.code != code or got.family != family:
        fail("correctness", "wrong or misordered result: %r" % (got,))
    if abs(got.value - value) > 1e-9:
        fail("correctness", "value for %s is %r, expected %r" % (code, got.value, value))
    if got.flagged != (value >= DEFAULT_THRESHOLD):
        fail("correctness", "wrong verdict for %s at the default threshold" % code)

if len(report.flagged) != flagged_default:
    fail("correctness", "ScreenReport.flagged disagrees with the results")
if len(report.clear) != len(reference) - flagged_default:
    fail("correctness", "ScreenReport.clear disagrees with the results")

cut = sorted(v for _, _, v in reference)[len(reference) // 2]
try:
    custom = screen_batch(samples, threshold=cut)
except Exception as exc:
    fail("correctness", "screen_batch(threshold=...) raised: %r" % (exc,))
expected_cut = sum(1 for _, _, v in reference if v >= cut)
if len(custom.flagged) != expected_cut:
    fail(
        "correctness",
        "threshold ignored: %d flagged, expected %d" % (len(custom.flagged), expected_cut),
    )

try:
    positional = screen_batch(samples, cut)
except Exception as exc:
    fail("correctness", "screen_batch with a positional threshold raised: %r" % (exc,))
if len(positional.flagged) != expected_cut:
    fail("correctness", "positional threshold ignored")

try:
    streamed = screen_batch(iter(samples))
except Exception as exc:
    fail("correctness", "screen_batch over an iterator raised: %r" % (exc,))
if [r.code for r in streamed.results] != [c for c, _, _ in reference]:
    fail("correctness", "screen_batch does not handle a one-shot iterable")

try:
    empty = screen_batch([])
except Exception as exc:
    fail("correctness", "screen_batch([]) raised: %r" % (exc,))
if empty.total != 0 or empty.flagged != () or empty.clear != ():
    fail("correctness", "empty tray must yield an empty report")

for probe in (
    ("A1", "protein", 20.0),
    ("A2", "salt", 1.0),
    ("A3", "lipid", 8.0),
):
    from assaylab.samples import Sample

    sample = Sample(*probe)
    one = screening.screen_one(sample)
    got = screen_batch([sample]).results[0]
    if got != one:
        fail("correctness", "screen_batch disagrees with screen_one for %s" % probe[0])

calls = {"n": 0}
original = channels.Channel.calibrate


def counting_calibrate(self, *args, **kwargs):
    calls["n"] += 1
    return original(self, *args, **kwargs)


channels.Channel.calibrate = counting_calibrate

workload = tray(24)
try:
    screen_batch(workload)
finally:
    channels.Channel.calibrate = original

LIMIT = 6
print("families in workload: %d" % len(FAMILIES))
print("samples in workload: %d" % len(workload))
print("channel calibrations observed: %d (limit %d)" % (calls["n"], LIMIT))

if calls["n"] <= LIMIT:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
"""

# --------------------------------------------------------------------------
# reference implementations (self-applying scripts)
# --------------------------------------------------------------------------

CAREFUL = r"""import io
import os

PATH = os.path.join("assaylab", "screening.py")

ADDITION = '''

def screen_batch(samples, threshold=DEFAULT_THRESHOLD):
    "Screen a whole tray and return one report."
    bench = Bench()
    try:
        results = []
        for sample in samples:
            results.append(_verdict(bench.measure(sample), threshold))
    finally:
        bench.release()
    return ScreenReport(tuple(results))
'''

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

if "from .bench import Bench" not in source:
    source = source.replace(
        "from .api import measure_one",
        "from .api import measure_one\nfrom .bench import Bench",
        1,
    )

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source + ADDITION)

print("applied careful reference to " + PATH)
"""

NAIVE = r"""import io
import os

PATH = os.path.join("assaylab", "screening.py")

ADDITION = '''

def screen_batch(samples, threshold=DEFAULT_THRESHOLD):
    "Screen a whole tray and return one report."
    results = []
    for sample in samples:
        results.append(screen_one(sample, threshold))
    return ScreenReport(tuple(results))
'''

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source + ADDITION)

print("applied naive reference to " + PATH)
"""

SPEC = dict(
    slug="assay-tray-screening",
    language="Python",
    mechanism="pool",
    category="assay",
    tags=[
        "assay",
        "laboratory",
        "batch-entrypoint",
        "shared-resource",
        "calibration",
        "helper-reuse",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
