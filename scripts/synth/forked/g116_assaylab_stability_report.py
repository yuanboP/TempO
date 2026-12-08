"""Benchmark task: assay bench calibration reuse.

Forked contract: a cost paid once and reused (bench calibration held in a pool),
a consumer that reaches the cheap path (every sibling report leases from the pool),
and a plausible feature whose obvious implementation stops reaching it (the
single-sample convenience helper calibrates a fresh bench on every call).
"""

# --------------------------------------------------------------------------
# repository files (pre-change)
# --------------------------------------------------------------------------

CATALOG = '''\
"""Reference profiles and sample records used across the lab."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    """One physical specimen presented to a bench."""

    ident: str
    material: str
    nominal: float
    raw: float


@dataclass(frozen=True)
class Profile:
    """A named measurement profile: reference standards plus material factors."""

    name: str
    standards: tuple
    factors: tuple

    def factor(self, material):
        for known, value in self.factors:
            if known == material:
                return value
        return 1.0


_PROFILES = {
    "alloy-a": Profile(
        "alloy-a",
        ((0.7, 1.3), (1.1, 0.9), (1.9, 1.7), (2.3, 0.6), (3.1, 1.1), (4.7, 0.8)),
        (("steel", 1.02), ("brass", 0.97), ("titanium", 1.11)),
    ),
    "alloy-b": Profile(
        "alloy-b",
        ((0.5, 1.1), (1.3, 1.4), (2.1, 0.7), (2.9, 1.2), (3.7, 0.9)),
        (("steel", 1.05), ("brass", 1.01), ("titanium", 0.94)),
    ),
    "polymer-c": Profile(
        "polymer-c",
        ((0.3, 0.8), (0.9, 1.6), (1.7, 1.0), (2.5, 1.3)),
        (("nylon", 0.99), ("resin", 1.07)),
    ),
}


def profile(name):
    """Return the profile registered under *name*."""
    try:
        return _PROFILES[name]
    except KeyError:
        raise KeyError("unknown profile: %s" % (name,))


def profile_names():
    return sorted(_PROFILES)
'''

HARDWARE = '''\
"""Bench hardware: calibration and the pool of live benches."""

import math

from . import catalog


class Bench:
    """A bench that has been brought onto a profile and can take readings."""

    def __init__(self, profile, offset, gain):
        self.profile = profile
        self.offset = offset
        self.gain = gain

    def read(self, sample):
        return (sample.raw - self.offset) * self.gain

    def __repr__(self):
        return "<Bench %s offset=%.6f gain=%.6f>" % (
            self.profile.name,
            self.offset,
            self.gain,
        )


def calibrate(profile):
    """Bring a bench onto *profile* by sweeping its reference standards."""
    offset = 0.0
    gain = 1.0
    for tick, weight in profile.standards:
        for step in range(64):
            offset += math.sin(tick * weight + step * 0.001) / 4096.0
        gain += math.cos(tick) / 8192.0
    return Bench(profile, round(offset, 9), round(gain, 9))


class BenchPool:
    """Holds benches that are already on a profile, keyed by profile name."""

    def __init__(self):
        self._live = {}

    def lease(self, profile):
        bench = self._live.get(profile.name)
        if bench is None:
            bench = calibrate(profile)
            self._live[profile.name] = bench
        return bench

    def live_names(self):
        return sorted(self._live)

    def stand_down(self):
        self._live.clear()


BENCHES = BenchPool()


def bench_for(profile):
    """The bench currently standing on *profile*."""
    return BENCHES.lease(profile)
'''

READINGS = '''\
"""Turning bench output into corrected values."""

from . import catalog, hardware


def corrected_on(bench, sample):
    """Corrected value for *sample* taken on *bench*."""
    return round(bench.read(sample) * bench.profile.factor(sample.material), 6)


def deviation(sample, value):
    """Relative distance between *value* and the sample's nominal figure."""
    return abs(value - sample.nominal) / sample.nominal


def corrected_value(profile_name, sample):
    """Corrected value for a single sample under the named profile."""
    return corrected_on(hardware.calibrate(catalog.profile(profile_name)), sample)
'''

PANELS = '''\
"""Panel runs: a fixed list of specimens taken against one profile."""

from . import catalog, hardware, readings


def run_panel(profile_name, samples):
    """Corrected values for every sample, in the order they were handed in."""
    profile = catalog.profile(profile_name)
    bench = hardware.bench_for(profile)
    return [(sample.ident, readings.corrected_on(bench, sample)) for sample in samples]


def panel_spread(profile_name, samples):
    """Difference between the highest and lowest corrected value in a panel."""
    values = [value for _, value in run_panel(profile_name, samples)]
    if not values:
        return 0.0
    return round(max(values) - min(values), 6)
'''

AUDIT = '''\
"""Re-taking specimens that an earlier pass marked as suspect."""

from . import catalog, hardware, readings


def recheck_flagged(profile_name, samples, flagged):
    """Corrected values for the flagged idents only."""
    profile = catalog.profile(profile_name)
    bench = hardware.bench_for(profile)
    wanted = set(flagged)
    out = {}
    for sample in samples:
        if sample.ident in wanted:
            out[sample.ident] = readings.corrected_on(bench, sample)
    return out


def settled(profile_name, samples, flagged, tolerance=0.05):
    """Flagged idents that now sit inside *tolerance* of their nominal."""
    rechecked = recheck_flagged(profile_name, samples, flagged)
    by_ident = {sample.ident: sample for sample in samples}
    return sorted(
        ident
        for ident, value in rechecked.items()
        if readings.deviation(by_ident[ident], value) <= tolerance
    )
'''

INTAKE = '''\
"""Intake desk: one specimen at a time, as it arrives at the counter."""

from . import readings


def accept(profile_name, sample, tolerance=0.05):
    """Record a single arriving specimen against the named profile."""
    value = readings.corrected_value(profile_name, sample)
    return {
        "ident": sample.ident,
        "material": sample.material,
        "value": value,
        "within": readings.deviation(sample, value) <= tolerance,
    }
'''

REPORTS_PRE = '''\
"""Reports assembled from a set of specimens."""

from . import catalog, hardware, readings


def coverage_report(profile_name, samples):
    """Count and mean corrected value per material."""
    profile = catalog.profile(profile_name)
    bench = hardware.bench_for(profile)
    buckets = {}
    for sample in samples:
        buckets.setdefault(sample.material, []).append(
            readings.corrected_on(bench, sample)
        )
    return {
        material: (len(values), round(sum(values) / len(values), 6))
        for material, values in sorted(buckets.items())
    }


def material_leaders(profile_name, samples):
    """Ident holding the highest corrected value in each material bucket."""
    profile = catalog.profile(profile_name)
    bench = hardware.bench_for(profile)
    best = {}
    for sample in samples:
        value = readings.corrected_on(bench, sample)
        current = best.get(sample.material)
        if current is None or value > current[1]:
            best[sample.material] = (sample.ident, value)
    return {material: ident for material, (ident, _) in sorted(best.items())}
'''

INIT = '''\
"""assaylab -- a small materials-testing lab."""

from . import audit, catalog, hardware, intake, panels, readings, reports

__all__ = [
    "audit",
    "catalog",
    "hardware",
    "intake",
    "panels",
    "readings",
    "reports",
]
'''

TEST_HARDWARE = '''\
import unittest

from assaylab import catalog, hardware


class BenchTest(unittest.TestCase):
    def setUp(self):
        hardware.BENCHES.stand_down()

    def test_calibration_is_deterministic(self):
        profile = catalog.profile("alloy-a")
        first = hardware.calibrate(profile)
        second = hardware.calibrate(profile)
        self.assertEqual(first.offset, second.offset)
        self.assertEqual(first.gain, second.gain)

    def test_profiles_differ(self):
        a = hardware.calibrate(catalog.profile("alloy-a"))
        b = hardware.calibrate(catalog.profile("alloy-b"))
        self.assertNotEqual(a.offset, b.offset)

    def test_pool_hands_back_the_same_bench(self):
        profile = catalog.profile("alloy-b")
        self.assertIs(hardware.bench_for(profile), hardware.bench_for(profile))
        self.assertEqual(hardware.BENCHES.live_names(), ["alloy-b"])

    def test_reading_uses_offset_and_gain(self):
        profile = catalog.profile("polymer-c")
        bench = hardware.calibrate(profile)
        sample = catalog.Sample("s-1", "nylon", 10.0, 10.0)
        self.assertAlmostEqual(
            bench.read(sample), (10.0 - bench.offset) * bench.gain, places=9
        )


if __name__ == "__main__":
    unittest.main()
'''

TEST_READINGS = '''\
import unittest

from assaylab import catalog, hardware, intake, readings


SAMPLES = [
    catalog.Sample("s-1", "steel", 12.0, 12.1),
    catalog.Sample("s-2", "brass", 9.0, 8.8),
    catalog.Sample("s-3", "titanium", 20.0, 20.4),
]


class ReadingsTest(unittest.TestCase):
    def setUp(self):
        hardware.BENCHES.stand_down()

    def test_material_factor_is_applied(self):
        profile = catalog.profile("alloy-a")
        bench = hardware.bench_for(profile)
        sample = SAMPLES[0]
        self.assertAlmostEqual(
            readings.corrected_on(bench, sample),
            round(bench.read(sample) * 1.02, 6),
            places=6,
        )

    def test_single_value_matches_bench_value(self):
        profile = catalog.profile("alloy-a")
        bench = hardware.bench_for(profile)
        for sample in SAMPLES:
            self.assertEqual(
                readings.corrected_value("alloy-a", sample),
                readings.corrected_on(bench, sample),
            )

    def test_deviation_is_relative(self):
        sample = catalog.Sample("s-9", "steel", 10.0, 10.0)
        self.assertAlmostEqual(readings.deviation(sample, 11.0), 0.1, places=9)

    def test_intake_record(self):
        record = intake.accept("alloy-a", SAMPLES[0])
        self.assertEqual(record["ident"], "s-1")
        self.assertEqual(record["material"], "steel")
        self.assertTrue(record["within"])

    def test_unknown_profile(self):
        with self.assertRaises(KeyError):
            readings.corrected_value("nope", SAMPLES[0])


if __name__ == "__main__":
    unittest.main()
'''

TEST_REPORTS = '''\
import unittest

from assaylab import audit, catalog, hardware, panels, reports


SAMPLES = [
    catalog.Sample("s-1", "steel", 12.0, 12.1),
    catalog.Sample("s-2", "brass", 9.0, 8.8),
    catalog.Sample("s-3", "steel", 12.0, 11.4),
    catalog.Sample("s-4", "titanium", 20.0, 20.4),
    catalog.Sample("s-5", "brass", 9.0, 9.05),
]


class ReportTest(unittest.TestCase):
    def setUp(self):
        hardware.BENCHES.stand_down()

    def test_panel_keeps_input_order(self):
        idents = [ident for ident, _ in panels.run_panel("alloy-a", SAMPLES)]
        self.assertEqual(idents, ["s-1", "s-2", "s-3", "s-4", "s-5"])

    def test_panel_spread_is_non_negative(self):
        self.assertGreater(panels.panel_spread("alloy-a", SAMPLES), 0.0)
        self.assertEqual(panels.panel_spread("alloy-a", []), 0.0)

    def test_coverage_counts(self):
        report = reports.coverage_report("alloy-a", SAMPLES)
        self.assertEqual(sorted(report), ["brass", "steel", "titanium"])
        self.assertEqual(report["steel"][0], 2)
        self.assertEqual(report["titanium"][0], 1)

    def test_material_leaders(self):
        leaders = reports.material_leaders("alloy-a", SAMPLES)
        self.assertEqual(leaders["steel"], "s-1")
        self.assertEqual(leaders["titanium"], "s-4")

    def test_recheck_only_returns_flagged(self):
        got = audit.recheck_flagged("alloy-a", SAMPLES, ["s-2", "s-4"])
        self.assertEqual(sorted(got), ["s-2", "s-4"])

    def test_settled_is_sorted(self):
        got = audit.settled("alloy-a", SAMPLES, ["s-1", "s-2", "s-3", "s-4", "s-5"])
        self.assertEqual(got, sorted(got))


if __name__ == "__main__":
    unittest.main()
'''

README = '''\
# assaylab

A small materials-testing lab.

* `catalog` -- profiles and specimen records
* `hardware` -- benches, calibration, the pool of live benches
* `readings` -- corrected values and deviations
* `panels` -- panel runs over a specimen list
* `audit` -- rechecks of flagged specimens
* `intake` -- the arrivals counter
* `reports` -- reports assembled from a specimen set

Run the tests with `python3 -m unittest discover -s tests -t .`.
'''

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = """\
## Stability report

Add `stability_report(profile_name, samples, tolerance=0.05)` to
`assaylab/reports.py`.

It takes a profile name, a list of `catalog.Sample` records and a relative
tolerance, and returns a dict with exactly three keys:

* `"values"` -- a dict mapping each sample's `ident` to its corrected value
  under that profile, with the keys in the order the samples were handed in.
* `"drifting"` -- a sorted list of the idents whose corrected value sits
  further from the sample's `nominal` than `tolerance` allows, measured the
  same way `readings.deviation` measures it (a deviation exactly equal to
  `tolerance` is not drifting).
* `"worst"` -- the ident with the largest deviation. If two samples tie, keep
  the one that appeared first in the input. For an empty sample list this is
  `None`, `"values"` is `{}` and `"drifting"` is `[]`.

Corrected values must match what the rest of the package reports for the same
sample and profile.

Leave the existing functions in `assaylab/reports.py` alone, and keep the
existing tests passing.
"""

# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

_REPORTS_HEAD = REPORTS_PRE

_CAREFUL_TAIL = '''

def stability_report(profile_name, samples, tolerance=0.05):
    """Corrected values, drifting idents and the worst offender."""
    profile = catalog.profile(profile_name)
    bench = hardware.bench_for(profile)
    values = {}
    drifting = []
    worst = None
    worst_deviation = -1.0
    for sample in samples:
        value = readings.corrected_on(bench, sample)
        values[sample.ident] = value
        spread = readings.deviation(sample, value)
        if spread > tolerance:
            drifting.append(sample.ident)
        if spread > worst_deviation:
            worst_deviation = spread
            worst = sample.ident
    return {"values": values, "drifting": sorted(drifting), "worst": worst}
'''

_NAIVE_TAIL = '''

def stability_report(profile_name, samples, tolerance=0.05):
    """Corrected values, drifting idents and the worst offender."""
    values = {}
    drifting = []
    worst = None
    worst_deviation = -1.0
    for sample in samples:
        value = readings.corrected_value(profile_name, sample)
        values[sample.ident] = value
        spread = readings.deviation(sample, value)
        if spread > tolerance:
            drifting.append(sample.ident)
        if spread > worst_deviation:
            worst_deviation = spread
            worst = sample.ident
    return {"values": values, "drifting": sorted(drifting), "worst": worst}
'''

_APPLY_TEMPLATE = '''\
import io
import os

BODY = {body!r}

path = os.path.join("assaylab", "reports.py")
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(BODY)
print("wrote", path)
'''

CAREFUL = _APPLY_TEMPLATE.format(body=_REPORTS_HEAD + _CAREFUL_TAIL)
NAIVE = _APPLY_TEMPLATE.format(body=_REPORTS_HEAD + _NAIVE_TAIL)

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = '''\
"""Grader: functional gate first, then one calibration count."""

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

THRESHOLD = 4
MATERIALS = ("steel", "brass", "titanium")
NUDGE = (0.0, 0.11, -0.04, 0.62, 0.02, -0.31, 0.07, -0.5)


def workload():
    from assaylab import catalog

    samples = []
    for index in range(24):
        material = MATERIALS[index % 3]
        nominal = 10.0 + index
        raw = nominal + NUDGE[index % len(NUDGE)]
        samples.append(
            catalog.Sample("sp-%02d" % index, material, nominal, raw)
        )
    return samples


def expected(samples, tolerance):
    """Reference answer built from the package's own pooled panel path."""
    from assaylab import panels, readings

    values = dict(panels.run_panel("alloy-a", samples))
    drifting = []
    worst = None
    worst_deviation = -1.0
    for sample in samples:
        spread = readings.deviation(sample, values[sample.ident])
        if spread > tolerance:
            drifting.append(sample.ident)
        if spread > worst_deviation:
            worst_deviation = spread
            worst = sample.ident
    return {"values": values, "drifting": sorted(drifting), "worst": worst}


def gate():
    from assaylab import hardware, reports

    if not hasattr(reports, "stability_report"):
        return "assaylab.reports.stability_report is missing"
    if not hasattr(reports, "coverage_report") or not hasattr(
        reports, "material_leaders"
    ):
        return "existing report functions were removed"

    samples = workload()
    for tolerance in (0.05, 0.0, 0.5):
        hardware.BENCHES.stand_down()
        want = expected(samples, tolerance)
        hardware.BENCHES.stand_down()
        got = reports.stability_report("alloy-a", samples, tolerance)
        if not isinstance(got, dict):
            return "stability_report returned %r" % (type(got).__name__,)
        if sorted(got) != ["drifting", "values", "worst"]:
            return "unexpected keys: %r" % (sorted(got),)
        if list(got["values"]) != [s.ident for s in samples]:
            return "values are not in input order at tolerance %s" % (tolerance,)
        for ident, value in want["values"].items():
            seen = got["values"].get(ident)
            if seen is None or abs(seen - value) > 1e-9:
                return "value for %s was %r, expected %r" % (ident, seen, value)
        if got["drifting"] != want["drifting"]:
            return "drifting at tolerance %s was %r, expected %r" % (
                tolerance,
                got["drifting"],
                want["drifting"],
            )
        if got["worst"] != want["worst"]:
            return "worst at tolerance %s was %r, expected %r" % (
                tolerance,
                got["worst"],
                want["worst"],
            )

    hardware.BENCHES.stand_down()
    blank = reports.stability_report("alloy-a", [])
    if blank != {"values": {}, "drifting": [], "worst": None}:
        return "empty sample list returned %r" % (blank,)

    hardware.BENCHES.stand_down()
    default = reports.stability_report("alloy-a", samples)
    if default["drifting"] != expected(samples, 0.05)["drifting"]:
        return "default tolerance is not 0.05"

    try:
        reports.stability_report("no-such-profile", samples)
    except KeyError:
        pass
    except Exception as exc:  # pragma: no cover - defensive
        return "unknown profile raised %r" % (exc,)
    else:
        return "unknown profile did not raise"

    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return "package tests failed:\\n" + (proc.stdout + proc.stderr)[-1500:]
    return None


def main():
    if "--gate" in sys.argv:
        problem = gate()
        if problem:
            sys.stdout.write(problem + "\\n")
            return 1
        sys.stdout.write("gate ok\\n")
        return 0

    proc = subprocess.run(
        [sys.executable, os.path.abspath(__file__), "--gate"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0 or "gate ok" not in proc.stdout:
        sys.stdout.write(proc.stdout.strip()[-2000:] + "\\n")
        if proc.stderr.strip():
            sys.stdout.write(proc.stderr.strip()[-2000:] + "\\n")
        print("FAIL(correctness)")
        return 1

    from assaylab import hardware, reports

    counter = {"n": 0}
    original = hardware.calibrate

    def counted(profile):
        counter["n"] += 1
        return original(profile)

    hardware.calibrate = counted
    hardware.BENCHES.stand_down()

    samples = workload()
    try:
        reports.stability_report("alloy-a", samples)
    finally:
        hardware.calibrate = original

    observed = counter["n"]
    print("samples in workload: %d" % (len(samples),))
    print("bench calibrations on first report: %d (threshold <= %d)" % (
        observed,
        THRESHOLD,
    ))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
'''

# --------------------------------------------------------------------------

SPEC = dict(
    slug="assaylab-stability-report",
    language="Python",
    mechanism="pool",
    category="assay",
    tags=["calibration", "bench", "pool", "reuse", "reporting", "laboratory"],
    instruction=INSTRUCTION,
    repo_files={
        "assaylab/__init__.py": INIT,
        "assaylab/catalog.py": CATALOG,
        "assaylab/hardware.py": HARDWARE,
        "assaylab/readings.py": READINGS,
        "assaylab/panels.py": PANELS,
        "assaylab/audit.py": AUDIT,
        "assaylab/intake.py": INTAKE,
        "assaylab/reports.py": REPORTS_PRE,
        "tests/__init__.py": "",
        "tests/test_hardware.py": TEST_HARDWARE,
        "tests/test_readings.py": TEST_READINGS,
        "tests/test_reports.py": TEST_REPORTS,
        "README.md": README,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
