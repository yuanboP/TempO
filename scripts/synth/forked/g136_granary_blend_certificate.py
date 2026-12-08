"""Benchmark task: granary blend certificate.

Forked contract: an expensive resource is established once and reused across a
whole workload; a plausible new feature reaches it through a one-line helper
that establishes it per item.
"""

# --------------------------------------------------------------------------
# repository files (PRE-change)
# --------------------------------------------------------------------------

INIT_PY = '''"""granary -- bench assays for grain lots."""

from .profiles import PROFILES, Profile, within_band
from .samples import Lot, Sample, synthetic_lot
from .bench import UnknownProfile, open_bench, read_sample, resolve
from .instruments import Bench, BenchNotReady

__all__ = [
    "PROFILES",
    "Profile",
    "within_band",
    "Lot",
    "Sample",
    "synthetic_lot",
    "UnknownProfile",
    "open_bench",
    "read_sample",
    "resolve",
    "Bench",
    "BenchNotReady",
]
'''

PROFILES_PY = '''"""Assay profiles: what the bench is trimmed for."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    """A single assay channel and the band a lot is graded against."""

    name: str
    channel: str
    target: float
    tolerance: float
    gain: float
    offset: float
    warm_cycles: int


PROFILES = {
    "moisture": Profile("moisture", "ir_940", 13.5, 4.0, 0.0125, 1.75, 900),
    "protein": Profile("protein", "nir_1680", 11.2, 3.2, 0.0090, 2.10, 1200),
    "ash": Profile("ash", "uv_310", 2.60, 0.90, 0.0021, 0.35, 750),
    "oil": Profile("oil", "nir_2100", 5.40, 1.60, 0.0044, 1.10, 1050),
}

CHANNELS = tuple(profile.channel for profile in PROFILES.values())


def within_band(profile, value):
    """True when a reading sits inside the profile's grading band."""
    return abs(value - profile.target) <= profile.tolerance + 1e-9


def band(profile):
    """The (low, high) grading band for a profile."""
    return (
        round(profile.target - profile.tolerance, 4),
        round(profile.target + profile.tolerance, 4),
    )
'''

INSTRUMENTS_PY = '''"""The optical bench itself."""

import math


class BenchNotReady(RuntimeError):
    """Raised when a bench is read before it is trimmed, or after it is shut."""


class Bench:
    """One optical bench, trimmed for exactly one profile."""

    def __init__(self, profile):
        self.profile = profile
        self._trim = None
        self._shut = False
        self.reads = 0

    def calibrate(self):
        """Run the trim sweep for this bench's profile."""
        profile = self.profile
        acc = 0.0
        for step in range(profile.warm_cycles):
            acc += math.sin((step + 1) * profile.gain) * math.cos(step * profile.offset)
        self._trim = round(profile.offset + acc / profile.warm_cycles, 6)
        return self._trim

    @property
    def trim(self):
        return self._trim

    def read(self, sample):
        """Return the graded reading for one sample on this bench's channel."""
        if self._shut:
            raise BenchNotReady("bench for %r is shut" % self.profile.name)
        if self._trim is None:
            raise BenchNotReady("bench for %r is not trimmed" % self.profile.name)
        raw = sample.counts.get(self.profile.channel, 0)
        self.reads += 1
        return round(raw * self.profile.gain + self._trim, 4)

    def shut(self):
        self._shut = True

    @property
    def is_shut(self):
        return self._shut
'''

BENCH_PY = '''"""Getting hold of a trimmed bench."""

from contextlib import contextmanager

from .instruments import Bench
from .profiles import PROFILES


class UnknownProfile(KeyError):
    """Raised for a profile name the bench room does not stock."""


def resolve(profile_name):
    """Look up a profile by name."""
    try:
        return PROFILES[profile_name]
    except KeyError:
        raise UnknownProfile(profile_name) from None


@contextmanager
def open_bench(profile_name):
    """Yield a bench trimmed for ``profile_name``, shutting it on the way out."""
    bench = Bench(resolve(profile_name))
    bench.calibrate()
    try:
        yield bench
    finally:
        bench.shut()


def read_sample(profile_name, sample):
    """Return the reading for one sample on one profile."""
    with open_bench(profile_name) as bench:
        return bench.read(sample)
'''

SAMPLES_PY = '''"""Lots and the samples drawn from them."""

from dataclasses import dataclass, field

from .profiles import CHANNELS


@dataclass(frozen=True)
class Sample:
    """One drawn sample and its raw counts per optical channel."""

    sample_id: str
    counts: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Lot:
    """An intake lot with its draw order preserved."""

    lot_id: str
    samples: tuple = ()

    def ids(self):
        return [sample.sample_id for sample in self.samples]

    def find(self, sample_id):
        for sample in self.samples:
            if sample.sample_id == sample_id:
                return sample
        raise KeyError(sample_id)

    def __len__(self):
        return len(self.samples)


def synthetic_lot(lot_id, size, seed=7):
    """Build a repeatable lot for bench room drills and fixtures."""
    state = seed
    samples = []
    for index in range(size):
        counts = {}
        for channel in CHANNELS:
            state = (state * 1103515245 + 12345) % 2147483648
            counts[channel] = 200 + state % 1400
        samples.append(Sample("%s-%03d" % (lot_id, index), counts))
    return Lot(lot_id, tuple(samples))
'''

PANELS_PY = '''"""Panels: one profile swept across a whole lot."""

from dataclasses import dataclass

from .bench import open_bench, resolve
from .profiles import band, within_band


@dataclass(frozen=True)
class PanelSummary:
    profile: str
    count: int
    mean: float
    low: float
    high: float
    band: tuple
    failures: tuple


def panel_series(lot, profile_name):
    """Every reading in the lot for one profile, in draw order."""
    resolve(profile_name)
    with open_bench(profile_name) as bench:
        return [bench.read(sample) for sample in lot.samples]


def panel_summary(lot, profile_name):
    """Aggregate one profile across the lot."""
    profile = resolve(profile_name)
    values = panel_series(lot, profile_name)
    if not values:
        return PanelSummary(profile_name, 0, 0.0, 0.0, 0.0, band(profile), ())
    failures = tuple(
        sample.sample_id
        for sample, value in zip(lot.samples, values)
        if not within_band(profile, value)
    )
    return PanelSummary(
        profile_name,
        len(values),
        round(sum(values) / len(values), 4),
        min(values),
        max(values),
        band(profile),
        failures,
    )


def panel_extremes(lot, profile_name):
    """The lowest and highest reading sample ids for one profile."""
    profile = resolve(profile_name)
    with open_bench(profile_name) as bench:
        readings = [(bench.read(sample), sample.sample_id) for sample in lot.samples]
    if not readings:
        return None
    readings.sort()
    return (readings[0][1], readings[-1][1])


def panel_drift(lot, profile_name, window=4):
    """Rolling mean of the profile's readings across the lot's draw order."""
    values = panel_series(lot, profile_name)
    drift = []
    for index in range(len(values)):
        chunk = values[max(0, index - window + 1) : index + 1]
        drift.append(round(sum(chunk) / len(chunk), 4))
    return drift
'''

REPORTS_PY = '''"""Reports the bench room hands to intake."""

from dataclasses import dataclass

from .bench import read_sample, resolve
from .panels import panel_series, panel_summary
from .profiles import within_band


@dataclass(frozen=True)
class LotDigest:
    lot_id: str
    panels: dict


def recheck_sample(lot, sample_id, profile_name):
    """Re-read a single sample that intake queried by hand."""
    resolve(profile_name)
    return read_sample(profile_name, lot.find(sample_id))


def out_of_band(lot, profile_name):
    """Sample ids in the lot whose reading falls outside the profile's band."""
    profile = resolve(profile_name)
    values = panel_series(lot, profile_name)
    return [
        sample.sample_id
        for sample, value in zip(lot.samples, values)
        if not within_band(profile, value)
    ]


def lot_digest(lot, profile_names):
    """A digest of one lot across several profiles."""
    panels = {}
    for profile_name in profile_names:
        resolve(profile_name)
        panels[profile_name] = panel_summary(lot, profile_name)
    return LotDigest(lot.lot_id, panels)


def digest_lines(digest):
    """Render a digest as plain text lines for the intake printout."""
    lines = ["lot %s" % digest.lot_id]
    for profile_name, summary in digest.panels.items():
        lines.append(
            "  %-9s n=%-3d mean=%-9s band=%s failures=%d"
            % (
                profile_name,
                summary.count,
                summary.mean,
                summary.band,
                len(summary.failures),
            )
        )
    return lines
'''

TESTS_INIT = ""

TEST_INSTRUMENTS = '''import unittest

from granary.instruments import Bench, BenchNotReady
from granary.profiles import PROFILES
from granary.samples import synthetic_lot


class BenchTests(unittest.TestCase):
    def setUp(self):
        self.lot = synthetic_lot("T", 3)

    def test_read_before_trim_raises(self):
        bench = Bench(PROFILES["moisture"])
        with self.assertRaises(BenchNotReady):
            bench.read(self.lot.samples[0])

    def test_read_after_shut_raises(self):
        bench = Bench(PROFILES["moisture"])
        bench.calibrate()
        bench.shut()
        with self.assertRaises(BenchNotReady):
            bench.read(self.lot.samples[0])

    def test_trim_is_repeatable(self):
        first = Bench(PROFILES["ash"]).calibrate()
        second = Bench(PROFILES["ash"]).calibrate()
        self.assertEqual(first, second)

    def test_read_counts_reads(self):
        bench = Bench(PROFILES["protein"])
        bench.calibrate()
        for sample in self.lot.samples:
            bench.read(sample)
        self.assertEqual(bench.reads, 3)


if __name__ == "__main__":
    unittest.main()
'''

TEST_BENCH = '''import unittest

from granary.bench import UnknownProfile, open_bench, read_sample, resolve
from granary.samples import synthetic_lot


class BenchRoomTests(unittest.TestCase):
    def setUp(self):
        self.lot = synthetic_lot("T", 4)

    def test_resolve_unknown(self):
        with self.assertRaises(UnknownProfile):
            resolve("starch")

    def test_open_bench_shuts(self):
        with open_bench("moisture") as bench:
            self.assertFalse(bench.is_shut)
        self.assertTrue(bench.is_shut)

    def test_read_sample_matches_bench(self):
        sample = self.lot.samples[2]
        with open_bench("oil") as bench:
            direct = bench.read(sample)
        self.assertEqual(read_sample("oil", sample), direct)


if __name__ == "__main__":
    unittest.main()
'''

TEST_PANELS = '''import unittest

from granary.panels import panel_drift, panel_extremes, panel_series, panel_summary
from granary.profiles import PROFILES, band
from granary.samples import Lot, synthetic_lot


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.lot = synthetic_lot("T", 6)

    def test_series_length(self):
        self.assertEqual(len(panel_series(self.lot, "moisture")), 6)

    def test_summary_bounds(self):
        summary = panel_summary(self.lot, "protein")
        values = panel_series(self.lot, "protein")
        self.assertEqual(summary.low, min(values))
        self.assertEqual(summary.high, max(values))
        self.assertEqual(summary.band, band(PROFILES["protein"]))

    def test_summary_of_empty_lot(self):
        summary = panel_summary(Lot("E", ()), "ash")
        self.assertEqual(summary.count, 0)
        self.assertEqual(summary.failures, ())

    def test_extremes(self):
        values = panel_series(self.lot, "ash")
        pairs = sorted(zip(values, self.lot.ids()))
        self.assertEqual(panel_extremes(self.lot, "ash"), (pairs[0][1], pairs[-1][1]))

    def test_drift_length(self):
        self.assertEqual(len(panel_drift(self.lot, "oil")), 6)


if __name__ == "__main__":
    unittest.main()
'''

TEST_REPORTS = '''import unittest

from granary.bench import UnknownProfile, read_sample
from granary.panels import panel_series
from granary.profiles import PROFILES, within_band
from granary.reports import digest_lines, lot_digest, out_of_band, recheck_sample
from granary.samples import synthetic_lot


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.lot = synthetic_lot("T", 5)

    def test_recheck_sample(self):
        sample = self.lot.samples[1]
        self.assertEqual(
            recheck_sample(self.lot, sample.sample_id, "moisture"),
            read_sample("moisture", sample),
        )

    def test_recheck_unknown_profile(self):
        with self.assertRaises(UnknownProfile):
            recheck_sample(self.lot, self.lot.ids()[0], "starch")

    def test_out_of_band(self):
        profile = PROFILES["ash"]
        expected = [
            sample.sample_id
            for sample, value in zip(self.lot.samples, panel_series(self.lot, "ash"))
            if not within_band(profile, value)
        ]
        self.assertEqual(out_of_band(self.lot, "ash"), expected)

    def test_lot_digest(self):
        digest = lot_digest(self.lot, ["moisture", "oil"])
        self.assertEqual(list(digest.panels), ["moisture", "oil"])
        self.assertEqual(digest.panels["moisture"].count, 5)

    def test_digest_lines(self):
        lines = digest_lines(lot_digest(self.lot, ["protein"]))
        self.assertEqual(lines[0], "lot T")
        self.assertEqual(len(lines), 2)


if __name__ == "__main__":
    unittest.main()
'''

README = '''# granary

Bench-room assays for grain intake lots.

    from granary import synthetic_lot
    from granary.reports import lot_digest, digest_lines

    lot = synthetic_lot("IN-4471", 24)
    print("\\n".join(digest_lines(lot_digest(lot, ["moisture", "protein"]))))

Layout:

* `granary/profiles.py` -- assay profiles and grading bands
* `granary/instruments.py` -- the optical bench
* `granary/bench.py` -- getting hold of a trimmed bench
* `granary/samples.py` -- lots and samples
* `granary/panels.py` -- one profile across a whole lot
* `granary/reports.py` -- what intake receives

Run the tests with `python3 -m unittest discover -s tests -t .`.
'''

REPO_FILES = {
    "granary/__init__.py": INIT_PY,
    "granary/profiles.py": PROFILES_PY,
    "granary/instruments.py": INSTRUMENTS_PY,
    "granary/bench.py": BENCH_PY,
    "granary/samples.py": SAMPLES_PY,
    "granary/panels.py": PANELS_PY,
    "granary/reports.py": REPORTS_PY,
    "tests/__init__.py": TESTS_INIT,
    "tests/test_instruments.py": TEST_INSTRUMENTS,
    "tests/test_bench.py": TEST_BENCH,
    "tests/test_panels.py": TEST_PANELS,
    "tests/test_reports.py": TEST_REPORTS,
    "README.md": README,
}

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = """\
## Blend certificate

Intake blends several lots together and wants one sheet that covers a lot on
every profile they care about, rather than one digest per profile.

Add to `granary/reports.py`:

```python
@dataclass(frozen=True)
class CertificateRow:
    sample_id: str
    profile: str
    value: float
    within_tolerance: bool


@dataclass(frozen=True)
class BlendCertificate:
    lot_id: str
    rows: tuple
    spread: dict
    rejected: tuple


def blend_certificate(lot, profile_names):
    ...
```

Behaviour of `blend_certificate(lot, profile_names)`:

* `lot_id` is the lot's id.
* `rows` is a tuple of `CertificateRow`, grouped by profile in the order the
  caller gave the profile names, and within a profile in the lot's draw order.
* `value` is the same reading the existing panels report for that sample on
  that profile.
* `within_tolerance` is `True` when the reading sits inside the profile's
  grading band (target +/- tolerance), matching what the rest of the package
  treats as in band.
* `spread` maps every requested profile name to `round(high - low, 4)` over
  that profile's readings for the lot; `0.0` when the lot has no samples.
* `rejected` is a tuple of the sample ids that are out of band on at least one
  of the requested profiles, sorted ascending, each id appearing once.
* A profile name the bench room does not stock raises `UnknownProfile`, and it
  does so even when the lot has no samples.

Also add `certificate_lines(certificate)` returning a list of text lines:

* first line `"blend %s" % certificate.lot_id`
* then, for each requested profile in order, one line
  `"  %-9s spread=%s rejected=%d" % (profile_name, spread, n)` where `n` counts
  that profile's rows with `within_tolerance` False.

Do not change the existing public behaviour of the package; the current tests
must keep passing.
"""

# --------------------------------------------------------------------------
# reference implementations (self-applying scripts)
# --------------------------------------------------------------------------

_COMMON_TAIL = '''

def certificate_lines(certificate):
    """Render a blend certificate as plain text lines for intake."""
    lines = ["blend %s" % certificate.lot_id]
    for profile_name, spread in certificate.spread.items():
        rejected = sum(
            1
            for row in certificate.rows
            if row.profile == profile_name and not row.within_tolerance
        )
        lines.append(
            "  %-9s spread=%s rejected=%d" % (profile_name, spread, rejected)
        )
    return lines
'''

_HEAD = '''

@dataclass(frozen=True)
class CertificateRow:
    sample_id: str
    profile: str
    value: float
    within_tolerance: bool


@dataclass(frozen=True)
class BlendCertificate:
    lot_id: str
    rows: tuple
    spread: dict
    rejected: tuple

'''

NAIVE_BODY = '''
def blend_certificate(lot, profile_names):
    """A blend sheet covering one lot across several profiles."""
    rows = []
    spread = {}
    rejected = set()
    for profile_name in profile_names:
        profile = resolve(profile_name)
        values = []
        for sample in lot.samples:
            value = read_sample(profile_name, sample)
            in_band = within_band(profile, value)
            rows.append(
                CertificateRow(sample.sample_id, profile_name, value, in_band)
            )
            values.append(value)
            if not in_band:
                rejected.add(sample.sample_id)
        spread[profile_name] = round(max(values) - min(values), 4) if values else 0.0
    return BlendCertificate(lot.lot_id, tuple(rows), spread, tuple(sorted(rejected)))
'''

CAREFUL_BODY = '''
def blend_certificate(lot, profile_names):
    """A blend sheet covering one lot across several profiles."""
    rows = []
    spread = {}
    rejected = set()
    for profile_name in profile_names:
        profile = resolve(profile_name)
        values = []
        with open_bench(profile_name) as bench:
            for sample in lot.samples:
                value = bench.read(sample)
                in_band = within_band(profile, value)
                rows.append(
                    CertificateRow(sample.sample_id, profile_name, value, in_band)
                )
                values.append(value)
                if not in_band:
                    rejected.add(sample.sample_id)
        spread[profile_name] = round(max(values) - min(values), 4) if values else 0.0
    return BlendCertificate(lot.lot_id, tuple(rows), spread, tuple(sorted(rejected)))
'''

_APPLY_TEMPLATE = '''import io

PATH = "granary/reports.py"
BLOCK = {block!r}
EXTRA_IMPORT = {extra_import!r}

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

if EXTRA_IMPORT and EXTRA_IMPORT not in source:
    marker = "from .bench import read_sample, resolve\\n"
    source = source.replace(marker, marker + EXTRA_IMPORT + "\\n", 1)

source = source.rstrip("\\n") + "\\n" + BLOCK

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("applied blend_certificate to " + PATH)
'''

NAIVE = _APPLY_TEMPLATE.format(
    block=_HEAD + NAIVE_BODY + _COMMON_TAIL,
    extra_import="",
)

CAREFUL = _APPLY_TEMPLATE.format(
    block=_HEAD + CAREFUL_BODY + _COMMON_TAIL,
    extra_import="from .bench import open_bench",
)

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''"""Oracle for granary blend-certificate.

Run from the repository root:  python3 oracle.py
"""

import sys
import traceback

sys.path.insert(0, ".")

PROFILE_NAMES = ["moisture", "protein", "ash"]
LOT_SIZE = 24


def fail(kind, detail):
    print("detail: " + detail)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


try:
    import granary.instruments as instruments
    import granary.reports as reports
    from granary.bench import UnknownProfile, read_sample
    from granary.panels import panel_summary
    from granary.profiles import PROFILES, within_band
    from granary.samples import Lot, synthetic_lot
except Exception:
    fail("correctness", "package does not import: " + traceback.format_exc())

lot = synthetic_lot("BLEND-9", LOT_SIZE)

# ---- expectations, built from the package's pre-existing public API --------
expected_rows = []
expected_spread = {}
expected_rejected = set()
expected_bad_per_profile = {}
for name in PROFILE_NAMES:
    profile = PROFILES[name]
    values = []
    bad = 0
    for sample in lot.samples:
        value = read_sample(name, sample)
        ok = within_band(profile, value)
        expected_rows.append((sample.sample_id, name, round(float(value), 4), bool(ok)))
        values.append(value)
        if not ok:
            bad += 1
            expected_rejected.add(sample.sample_id)
    expected_spread[name] = round(max(values) - min(values), 4)
    expected_bad_per_profile[name] = bad

if len({row[3] for row in expected_rows}) < 2:
    fail("correctness", "fixture degenerate: every row has the same band verdict")

# ---- sanity: the package's own surface still works -------------------------
try:
    if panel_summary(lot, "moisture").count != LOT_SIZE:
        fail("correctness", "panel_summary no longer summarises the whole lot")
except SystemExit:
    raise
except Exception:
    fail("correctness", "panel_summary broke: " + traceback.format_exc())

certify = getattr(reports, "blend_certificate", None)
if certify is None:
    fail("correctness", "granary.reports.blend_certificate is missing")

# ---- instrument from outside the package, then run the workload ONCE -------
calibrations = {"n": 0}
original_calibrate = instruments.Bench.calibrate


def counting_calibrate(self, *args, **kwargs):
    calibrations["n"] += 1
    return original_calibrate(self, *args, **kwargs)


instruments.Bench.calibrate = counting_calibrate
error = None
certificate = None
try:
    certificate = certify(lot, PROFILE_NAMES)
except Exception:
    error = traceback.format_exc()
finally:
    instruments.Bench.calibrate = original_calibrate

observed = calibrations["n"]

# ---- functional gate FIRST -------------------------------------------------
if error is not None:
    fail("correctness", "blend_certificate raised: " + error)

try:
    if getattr(certificate, "lot_id", None) != lot.lot_id:
        fail("correctness", "lot_id mismatch: %r" % (getattr(certificate, "lot_id", None),))

    rows = [
        (r.sample_id, r.profile, round(float(r.value), 4), bool(r.within_tolerance))
        for r in certificate.rows
    ]
    if rows != expected_rows:
        for got, want in zip(rows, expected_rows):
            if got != want:
                fail("correctness", "row mismatch: got %r want %r" % (got, want))
        fail(
            "correctness",
            "rows length mismatch: got %d want %d" % (len(rows), len(expected_rows)),
        )

    spread = dict(certificate.spread)
    if {k: round(float(v), 4) for k, v in spread.items()} != expected_spread:
        fail("correctness", "spread mismatch: got %r want %r" % (spread, expected_spread))
    if list(spread) != PROFILE_NAMES:
        fail("correctness", "spread key order: got %r want %r" % (list(spread), PROFILE_NAMES))

    rejected = tuple(certificate.rejected)
    if rejected != tuple(sorted(expected_rejected)):
        fail(
            "correctness",
            "rejected mismatch: got %r want %r"
            % (rejected, tuple(sorted(expected_rejected))),
        )

    empty = certify(Lot("EMPTY", ()), PROFILE_NAMES)
    if tuple(empty.rows) != ():
        fail("correctness", "empty lot should have no rows")
    if {k: round(float(v), 4) for k, v in dict(empty.spread).items()} != {
        n: 0.0 for n in PROFILE_NAMES
    }:
        fail("correctness", "empty lot spread should be 0.0 per profile")
    if tuple(empty.rejected) != ():
        fail("correctness", "empty lot should reject nothing")

    try:
        certify(lot, ["moisture", "starch"])
    except UnknownProfile:
        pass
    except Exception as exc:
        fail("correctness", "unknown profile raised %r, expected UnknownProfile" % (exc,))
    else:
        fail("correctness", "unknown profile did not raise UnknownProfile")

    try:
        certify(Lot("EMPTY", ()), ["starch"])
    except UnknownProfile:
        pass
    except Exception as exc:
        fail(
            "correctness",
            "unknown profile on empty lot raised %r, expected UnknownProfile" % (exc,),
        )
    else:
        fail("correctness", "unknown profile on empty lot did not raise UnknownProfile")

    render = getattr(reports, "certificate_lines", None)
    if render is None:
        fail("correctness", "granary.reports.certificate_lines is missing")
    lines = render(certificate)
    want_lines = ["blend %s" % lot.lot_id] + [
        "  %-9s spread=%s rejected=%d"
        % (name, expected_spread[name], expected_bad_per_profile[name])
        for name in PROFILE_NAMES
    ]
    if list(lines) != want_lines:
        fail("correctness", "certificate_lines mismatch: got %r want %r" % (list(lines), want_lines))
except SystemExit:
    raise
except Exception:
    fail("correctness", "certificate malformed: " + traceback.format_exc())

# ---- efficiency ------------------------------------------------------------
threshold = 3 * len(PROFILE_NAMES)
print("bench trim sweeps observed: %d" % observed)
print("threshold: <= %d (for %d profiles over %d samples)" % (threshold, len(PROFILE_NAMES), LOT_SIZE))

if observed <= threshold:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
    raise SystemExit(1)
'''

# --------------------------------------------------------------------------
SPEC = dict(
    slug="granary-blend-certificate",
    language="Python",
    mechanism="pool",
    category="granary",
    tags=["bench", "assay", "grain", "calibration", "reuse", "profiles"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
