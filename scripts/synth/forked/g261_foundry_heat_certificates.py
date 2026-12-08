"""Benchmark task: foundry heat certificates.

Forked contract (redis pipeline -> per-key round trips):
  * an expensive round trip already exists and is already batched for its
    current callers (Spectrometer.sweep via read_many),
  * a one-line convenience helper (read_one) reaches the same round trip for a
    single sample and is used legitimately in a single-sample context,
  * the new multi-sample feature has an obvious implementation that loops over
    read_one and pays one arc burn per sample.
"""

# ---------------------------------------------------------------- repo files

INIT_PY = '''"""crucible -- bench assay tooling for a small alloy foundry."""

from .bench import SampleBench, UnknownSample
from .spectrometer import Spectrometer
from .heats import Heat, Sample, heat_from_ids
from .specs import SpecBook, deviations, within_spec

__all__ = [
    "SampleBench",
    "UnknownSample",
    "Spectrometer",
    "Heat",
    "Sample",
    "heat_from_ids",
    "SpecBook",
    "deviations",
    "within_spec",
]
'''

BENCH_PY = '''"""Sample bench: the rack of drilled buttons sitting under the arc head."""


class UnknownSample(KeyError):
    """Raised when a sample id is not seated on the bench."""


class SampleBench:
    """Holds the composition of every button currently racked."""

    def __init__(self, readings=None):
        self._readings = {sid: dict(ch) for sid, ch in (readings or {}).items()}

    def seat(self, sample_id, channels):
        self._readings[sample_id] = dict(channels)

    def has(self, sample_id):
        return sample_id in self._readings

    def seated(self):
        return sorted(self._readings)

    def load_rack(self, sample_ids):
        """Clamp the listed buttons under the arc head and burn them."""
        rack = {}
        for sample_id in sample_ids:
            if sample_id not in self._readings:
                raise UnknownSample(sample_id)
            rack[sample_id] = dict(self._readings[sample_id])
        return rack
'''

SPECTROMETER_PY = '''"""Arc spectrometer driver."""

from .bench import UnknownSample


class Spectrometer:
    """Bench-mounted arc spectrometer bolted over a :class:`SampleBench`."""

    def __init__(self, bench, channels=("C", "Mn", "Si", "Cr", "Ni")):
        self._bench = bench
        self._channels = tuple(channels)

    @property
    def channels(self):
        return self._channels

    def sweep(self, sample_ids):
        rack = self._bench.load_rack(sample_ids)
        out = {}
        for sample_id in sample_ids:
            raw = rack[sample_id]
            out[sample_id] = {ch: float(raw.get(ch, 0.0)) for ch in self._channels}
        return out

    def read_many(self, sample_ids):
        ordered = list(dict.fromkeys(sample_ids))
        if not ordered:
            return {}
        for sample_id in ordered:
            if not self._bench.has(sample_id):
                raise UnknownSample(sample_id)
        return self.sweep(ordered)

    def read_one(self, sample_id):
        return self.read_many([sample_id])[sample_id]
'''

HEATS_PY = '''"""Heats and the buttons drilled from them."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    sample_id: str
    position: int


@dataclass(frozen=True)
class Heat:
    heat_id: str
    grade: str
    samples: tuple

    def sample_ids(self):
        return [sample.sample_id for sample in self.samples]


def heat_from_ids(heat_id, grade, sample_ids):
    samples = tuple(Sample(sid, i) for i, sid in enumerate(sample_ids))
    return Heat(heat_id, grade, samples)
'''

SPECS_PY = '''"""Grade books and tolerance arithmetic."""


class SpecBook:
    """Maps a grade name to its per-element tolerance window."""

    def __init__(self, grades=None):
        self._grades = {name: dict(win) for name, win in (grades or {}).items()}

    def add(self, grade, window):
        self._grades[grade] = dict(window)

    def grades(self):
        return sorted(self._grades)

    def for_grade(self, grade):
        return dict(self._grades[grade])


def deviations(channels, spec):
    """Signed distance outside each tolerance window; 0.0 when inside."""
    out = {}
    for element in sorted(spec):
        low, high = spec[element]
        value = float(channels.get(element, 0.0))
        if value < low:
            out[element] = round(value - low, 4)
        elif value > high:
            out[element] = round(value - high, 4)
        else:
            out[element] = 0.0
    return out


def within_spec(devs):
    return all(value == 0.0 for value in devs.values())


def worst_deviation(devs):
    return max((abs(value) for value in devs.values()), default=0.0)
'''

GRADING_PY = '''"""Pass/fail grading of a whole heat."""

from dataclasses import dataclass

from .specs import deviations, within_spec


@dataclass(frozen=True)
class HeatGrade:
    heat_id: str
    grade: str
    sampled: int
    failures: tuple

    @property
    def clean(self):
        return not self.failures


def grade_heat(spec_book, spectrometer, heat):
    spec = spec_book.for_grade(heat.grade)
    readings = spectrometer.read_many(heat.sample_ids())
    failures = []
    for sample in heat.samples:
        devs = deviations(readings[sample.sample_id], spec)
        if not within_spec(devs):
            failures.append(sample.sample_id)
    return HeatGrade(heat.heat_id, heat.grade, len(heat.samples), tuple(sorted(failures)))
'''

BLENDING_PY = '''"""Trim additions needed to walk a heat onto a target grade."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TrimPlan:
    heat_id: str
    target_grade: str
    additions: dict


def mean_composition(spectrometer, sample_ids):
    readings = spectrometer.read_many(sample_ids)
    if not readings:
        return {}
    totals = {}
    for channels in readings.values():
        for element, value in channels.items():
            totals[element] = totals.get(element, 0.0) + value
    return {element: round(total / len(readings), 4) for element, total in totals.items()}


def plan_blend(spec_book, spectrometer, heat, target_grade):
    spec = spec_book.for_grade(target_grade)
    mean = mean_composition(spectrometer, heat.sample_ids())
    additions = {}
    for element in sorted(spec):
        low, high = spec[element]
        value = mean.get(element, 0.0)
        if value < low:
            additions[element] = round(low - value, 4)
        elif value > high:
            additions[element] = 0.0
        else:
            additions[element] = 0.0
    return TrimPlan(heat.heat_id, target_grade, additions)
'''

RECALIBRATE_PY = '''"""Daily drift check against the certified reference button."""


def drift_against_reference(spectrometer, reference_id, certified):
    """Compare the one certified button on the bench with its paper values."""
    channels = spectrometer.read_one(reference_id)
    return {
        element: round(float(channels.get(element, 0.0)) - float(value), 4)
        for element, value in sorted(certified.items())
    }


def drift_is_acceptable(drift, limit=0.02):
    return all(abs(value) <= limit for value in drift.values())
'''

CERTIFICATES_PY = '''"""Mill certificates issued for a finished heat."""

from dataclasses import dataclass

from .specs import deviations, within_spec, worst_deviation

IN_SPEC = "in-spec"
OUT_OF_SPEC = "out-of-spec"


@dataclass(frozen=True)
class CertificateRow:
    sample_id: str
    position: int
    deviations: dict
    verdict: str


@dataclass(frozen=True)
class Certificate:
    heat_id: str
    grade: str
    rows: tuple

    @property
    def accepted(self):
        return all(row.verdict == IN_SPEC for row in self.rows)

    def failing_rows(self):
        return tuple(row for row in self.rows if row.verdict == OUT_OF_SPEC)


def verdict_for(devs):
    return IN_SPEC if within_spec(devs) else OUT_OF_SPEC


def row_for(sample, channels, spec):
    devs = deviations(channels, spec)
    return CertificateRow(sample.sample_id, sample.position, devs, verdict_for(devs))


def render(certificate):
    lines = ["CERT %s grade=%s" % (certificate.heat_id, certificate.grade)]
    for row in certificate.rows:
        lines.append(
            "  %s pos=%d %s worst=%.4f"
            % (row.sample_id, row.position, row.verdict, worst_deviation(row.deviations))
        )
    lines.append("ACCEPTED" if certificate.accepted else "REJECTED")
    return "\\n".join(lines)
'''

TESTS_PY = '''import unittest

from crucible import SampleBench, Spectrometer, SpecBook, heat_from_ids
from crucible.bench import UnknownSample
from crucible.blending import mean_composition, plan_blend
from crucible.certificates import Certificate, CertificateRow, render, row_for
from crucible.grading import grade_heat
from crucible.recalibrate import drift_against_reference, drift_is_acceptable
from crucible.specs import deviations, within_spec, worst_deviation

GRADES = {
    "A36": {"C": (0.10, 0.30), "Mn": (0.60, 1.20), "Si": (0.10, 0.40)},
    "316L": {"C": (0.00, 0.03), "Cr": (16.0, 18.0), "Ni": (10.0, 14.0)},
}


def build_bench():
    bench = SampleBench()
    bench.seat("B-001", {"C": 0.20, "Mn": 0.90, "Si": 0.25, "Cr": 0.1, "Ni": 0.1})
    bench.seat("B-002", {"C": 0.45, "Mn": 0.90, "Si": 0.25, "Cr": 0.1, "Ni": 0.1})
    bench.seat("B-003", {"C": 0.15, "Mn": 0.30, "Si": 0.25, "Cr": 0.1, "Ni": 0.1})
    bench.seat("REF-1", {"C": 0.20, "Mn": 1.00, "Si": 0.20, "Cr": 0.0, "Ni": 0.0})
    return bench


class SpecTests(unittest.TestCase):
    def test_inside_window_is_zero(self):
        devs = deviations({"C": 0.20, "Mn": 0.90, "Si": 0.25}, GRADES["A36"])
        self.assertEqual(devs, {"C": 0.0, "Mn": 0.0, "Si": 0.0})
        self.assertTrue(within_spec(devs))

    def test_outside_window_is_signed(self):
        devs = deviations({"C": 0.45, "Mn": 0.30, "Si": 0.25}, GRADES["A36"])
        self.assertEqual(devs["C"], 0.15)
        self.assertEqual(devs["Mn"], -0.3)
        self.assertFalse(within_spec(devs))
        self.assertAlmostEqual(worst_deviation(devs), 0.3)


class SpectrometerTests(unittest.TestCase):
    def test_read_many_orders_and_dedupes(self):
        spectro = Spectrometer(build_bench())
        readings = spectro.read_many(["B-002", "B-001", "B-002"])
        self.assertEqual(sorted(readings), ["B-001", "B-002"])
        self.assertAlmostEqual(readings["B-002"]["C"], 0.45)

    def test_read_many_empty(self):
        self.assertEqual(Spectrometer(build_bench()).read_many([]), {})

    def test_unknown_sample(self):
        spectro = Spectrometer(build_bench())
        with self.assertRaises(UnknownSample):
            spectro.read_many(["B-001", "NOPE"])
        with self.assertRaises(UnknownSample):
            spectro.read_one("NOPE")

    def test_read_one(self):
        spectro = Spectrometer(build_bench())
        self.assertAlmostEqual(spectro.read_one("B-001")["Mn"], 0.90)


class GradingTests(unittest.TestCase):
    def test_grade_heat_lists_failures(self):
        spectro = Spectrometer(build_bench())
        heat = heat_from_ids("H-77", "A36", ["B-001", "B-002", "B-003"])
        result = grade_heat(SpecBook(GRADES), spectro, heat)
        self.assertEqual(result.sampled, 3)
        self.assertEqual(result.failures, ("B-002", "B-003"))
        self.assertFalse(result.clean)

    def test_clean_heat(self):
        spectro = Spectrometer(build_bench())
        heat = heat_from_ids("H-78", "A36", ["B-001"])
        self.assertTrue(grade_heat(SpecBook(GRADES), spectro, heat).clean)


class BlendingTests(unittest.TestCase):
    def test_mean_composition(self):
        spectro = Spectrometer(build_bench())
        mean = mean_composition(spectro, ["B-001", "B-003"])
        self.assertAlmostEqual(mean["C"], 0.175)
        self.assertAlmostEqual(mean["Mn"], 0.6)

    def test_plan_blend_adds_up_to_low_limit(self):
        spectro = Spectrometer(build_bench())
        heat = heat_from_ids("H-79", "A36", ["B-001", "B-003"])
        plan = plan_blend(SpecBook(GRADES), spectro, heat, "A36")
        self.assertEqual(plan.target_grade, "A36")
        self.assertAlmostEqual(plan.additions["Mn"], 0.0)
        self.assertAlmostEqual(plan.additions["C"], 0.0)


class RecalibrateTests(unittest.TestCase):
    def test_drift(self):
        spectro = Spectrometer(build_bench())
        drift = drift_against_reference(spectro, "REF-1", {"C": 0.20, "Mn": 1.00})
        self.assertEqual(drift, {"C": 0.0, "Mn": 0.0})
        self.assertTrue(drift_is_acceptable(drift))


class CertificateTests(unittest.TestCase):
    def test_row_and_render(self):
        heat = heat_from_ids("H-80", "A36", ["B-001", "B-002"])
        spectro = Spectrometer(build_bench())
        spec = SpecBook(GRADES).for_grade("A36")
        readings = spectro.read_many(heat.sample_ids())
        rows = tuple(row_for(s, readings[s.sample_id], spec) for s in heat.samples)
        cert = Certificate("H-80", "A36", rows)
        self.assertFalse(cert.accepted)
        self.assertEqual(len(cert.failing_rows()), 1)
        text = render(cert)
        self.assertIn("CERT H-80 grade=A36", text)
        self.assertIn("B-002 pos=1 out-of-spec worst=0.1500", text)
        self.assertTrue(text.endswith("REJECTED"))

    def test_row_type(self):
        row = CertificateRow("B-001", 0, {"C": 0.0}, "in-spec")
        self.assertEqual(row.position, 0)


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''# crucible

Bench assay tooling for a small alloy foundry.

* `bench.py` - the rack of drilled buttons under the arc head
* `spectrometer.py` - arc spectrometer driver
* `specs.py` - grade books and tolerance arithmetic
* `grading.py` - pass/fail grading of a heat
* `blending.py` - trim additions toward a target grade
* `recalibrate.py` - daily drift check against the certified reference button
* `certificates.py` - mill certificates issued for a finished heat

Run the tests with `python3 -m unittest discover -s tests -t .`
'''

# ---------------------------------------------------------------- instruction

INSTRUCTION = """\
## Issue the mill certificate for a finished heat

`crucible/certificates.py` can already describe a single button (`row_for`) and
print a finished certificate (`render`), but nothing assembles one. The shop
floor still pastes rows together by hand before shipping.

Add `certify_heat(spec_book, spectrometer, heat)` to `crucible/certificates.py`.
It returns a `Certificate` for `heat` judged against the tolerance window of the
heat's own grade.

Behaviour:

* `heat_id` and `grade` on the returned certificate come from `heat`.
* `rows` holds one `CertificateRow` per sample in `heat.samples`, in the same
  order the samples appear on the heat.
* Each row carries the sample's id and position, its per-element `deviations`
  against the grade window, and the matching `in-spec` / `out-of-spec` verdict.
* A heat with no samples yields a certificate with no rows, which is `accepted`.
* If a sample on the heat is not seated on the bench, the `UnknownSample` raised
  by the spectrometer propagates out of `certify_heat`.

The existing tests must keep passing.
"""

# ---------------------------------------------------------------- references

_APPLY_TAIL = '''
with io.open(PATH, "r", encoding="utf-8") as fh:
    src = fh.read()
if not src.endswith("\\n"):
    src += "\\n"
src += "\\n" + ADDITION.lstrip("\\n")
with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.write(src)
print("applied ->", PATH)
'''

CAREFUL = '''#!/usr/bin/env python3
"""Apply the careful reference implementation of certify_heat."""
import io, os

PATH = os.path.join("crucible", "certificates.py")

ADDITION = """
def certify_heat(spec_book, spectrometer, heat):
    spec = spec_book.for_grade(heat.grade)
    sample_ids = heat.sample_ids()
    readings = spectrometer.read_many(sample_ids)
    rows = []
    for sample in heat.samples:
        channels = readings[sample.sample_id]
        rows.append(row_for(sample, channels, spec))
    return Certificate(heat.heat_id, heat.grade, tuple(rows))
"""
''' + _APPLY_TAIL

NAIVE = '''#!/usr/bin/env python3
"""Apply the naive (correct, costlier) reference implementation of certify_heat."""
import io, os

PATH = os.path.join("crucible", "certificates.py")

ADDITION = """
def certify_heat(spec_book, spectrometer, heat):
    spec = spec_book.for_grade(heat.grade)
    rows = tuple(
        row_for(sample, spectrometer.read_one(sample.sample_id), spec)
        for sample in heat.samples
    )
    return Certificate(heat.heat_id, heat.grade, rows)
"""
''' + _APPLY_TAIL

# ---------------------------------------------------------------- oracle

ORACLE = r'''#!/usr/bin/env python3
"""Oracle for foundry-heat-certificates. Run with python3 from the repo root."""
import os
import subprocess
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 3
N_SAMPLES = 24

ELEMENTS = ("C", "Mn", "Si", "Cr", "Ni")
GRADE = {"C": (0.10, 0.30), "Mn": (0.60, 1.20), "Si": (0.10, 0.40)}


def fail(reason):
    print("FAIL(%s)" % reason)
    sys.exit(1)


def make_readings(n):
    readings = {}
    for i in range(n):
        sid = "B-%04d" % i
        readings[sid] = {
            "C": round(0.05 + (i % 7) * 0.05, 4),
            "Mn": round(0.40 + (i % 5) * 0.25, 4),
            "Si": round(0.05 + (i % 3) * 0.15, 4),
            "Cr": 0.1,
            "Ni": 0.1,
        }
    return readings


def expected_devs(channels):
    out = {}
    for element in sorted(GRADE):
        low, high = GRADE[element]
        value = float(channels.get(element, 0.0))
        if value < low:
            out[element] = round(value - low, 4)
        elif value > high:
            out[element] = round(value - high, 4)
        else:
            out[element] = 0.0
    return out


# ------------------------------------------------------------ correctness
try:
    import crucible.certificates as cert_mod
    import crucible.spectrometer as spectro_mod
    from crucible.bench import SampleBench, UnknownSample
    from crucible.heats import heat_from_ids
    from crucible.specs import SpecBook
except Exception as exc:  # pragma: no cover
    print("import error: %r" % (exc,))
    fail("correctness")

certify_heat = getattr(cert_mod, "certify_heat", None)
if not callable(certify_heat):
    print("crucible.certificates.certify_heat is missing")
    fail("correctness")

proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
    capture_output=True, text=True, cwd=os.getcwd(),
)
if proc.returncode != 0:
    print(proc.stdout[-2000:])
    print(proc.stderr[-2000:])
    print("existing package tests do not pass")
    fail("correctness")

readings = make_readings(N_SAMPLES)
spec_book = SpecBook({"A36": GRADE})

gate_ids = ["B-%04d" % i for i in (0, 3, 5, 9)]
gate_bench = SampleBench({sid: readings[sid] for sid in gate_ids})
gate_heat = heat_from_ids("H-GATE", "A36", gate_ids)
gate_spectro = spectro_mod.Spectrometer(gate_bench)

try:
    cert = certify_heat(spec_book, gate_spectro, gate_heat)
except Exception as exc:
    print("certify_heat raised on the gate heat: %r" % (exc,))
    fail("correctness")

if getattr(cert, "heat_id", None) != "H-GATE" or getattr(cert, "grade", None) != "A36":
    print("certificate header is wrong: %r / %r" % (
        getattr(cert, "heat_id", None), getattr(cert, "grade", None)))
    fail("correctness")

rows = list(getattr(cert, "rows", ()) or ())
if len(rows) != len(gate_ids):
    print("expected %d rows, got %d" % (len(gate_ids), len(rows)))
    fail("correctness")

for position, (row, sid) in enumerate(zip(rows, gate_ids)):
    want = expected_devs(readings[sid])
    if row.sample_id != sid:
        print("row %d: expected sample %s, got %s" % (position, sid, row.sample_id))
        fail("correctness")
    if row.position != position:
        print("row %d: expected position %d, got %r" % (position, position, row.position))
        fail("correctness")
    if dict(row.deviations) != want:
        print("row %s: expected %r, got %r" % (sid, want, dict(row.deviations)))
        fail("correctness")
    verdict = cert_mod.IN_SPEC if all(v == 0.0 for v in want.values()) else cert_mod.OUT_OF_SPEC
    if row.verdict != verdict:
        print("row %s: expected verdict %s, got %r" % (sid, verdict, row.verdict))
        fail("correctness")

if cert.accepted is not all(r.verdict == cert_mod.IN_SPEC for r in rows):
    print("accepted flag disagrees with the rows")
    fail("correctness")

try:
    cert_mod.render(cert)
except Exception as exc:
    print("render() failed on the produced certificate: %r" % (exc,))
    fail("correctness")

clean_ids = [sid for sid in readings if all(v == 0.0 for v in expected_devs(readings[sid]).values())]
if clean_ids:
    clean_ids = sorted(clean_ids)[:2]
    clean_bench = SampleBench({sid: readings[sid] for sid in clean_ids})
    clean_cert = certify_heat(
        spec_book, spectro_mod.Spectrometer(clean_bench),
        heat_from_ids("H-CLEAN", "A36", clean_ids))
    if not clean_cert.accepted:
        print("a heat whose samples are all inside the window was not accepted")
        fail("correctness")

empty_cert = certify_heat(
    spec_book, spectro_mod.Spectrometer(SampleBench({})),
    heat_from_ids("H-EMPTY", "A36", []))
if list(empty_cert.rows) or not empty_cert.accepted:
    print("empty heat should yield an accepted certificate with no rows")
    fail("correctness")

missing_bench = SampleBench({gate_ids[0]: readings[gate_ids[0]]})
try:
    certify_heat(spec_book, spectro_mod.Spectrometer(missing_bench),
                 heat_from_ids("H-MISS", "A36", [gate_ids[0], "B-9999"]))
except UnknownSample:
    pass
except Exception as exc:
    print("expected UnknownSample for an unseated sample, got %r" % (exc,))
    fail("correctness")
else:
    print("expected UnknownSample for an unseated sample, nothing was raised")
    fail("correctness")

# ------------------------------------------------------------ measurement
original_sweep = spectro_mod.Spectrometer.sweep
counter = {"n": 0}


def counting_sweep(self, sample_ids):
    counter["n"] += 1
    return original_sweep(self, sample_ids)


spectro_mod.Spectrometer.sweep = counting_sweep
try:
    work_ids = ["B-%04d" % i for i in range(N_SAMPLES)]
    work_bench = SampleBench(readings)
    work_heat = heat_from_ids("H-WORK", "A36", work_ids)
    work_spectro = spectro_mod.Spectrometer(work_bench)
    counter["n"] = 0
    result = certify_heat(spec_book, work_spectro, work_heat)
finally:
    spectro_mod.Spectrometer.sweep = original_sweep

if len(list(result.rows)) != N_SAMPLES:
    print("workload heat produced %d rows, expected %d" % (len(list(result.rows)), N_SAMPLES))
    fail("correctness")
for row, sid in zip(result.rows, work_ids):
    if row.sample_id != sid or dict(row.deviations) != expected_devs(readings[sid]):
        print("workload row %s is wrong" % sid)
        fail("correctness")

observed = counter["n"]
print("arc sweeps on first certification of %d samples: %d (threshold <= %d)"
      % (N_SAMPLES, observed, THRESHOLD))

if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)
print("FAIL(regressed)")
sys.exit(1)
'''

# ---------------------------------------------------------------- spec

SPEC = dict(
    slug="foundry-heat-certificates",
    language="Python",
    mechanism="batch",
    category="foundry",
    tags=[
        "foundry",
        "metallurgy",
        "assay",
        "batching",
        "round-trips",
        "certificates",
        "spectrometer",
    ],
    instruction=INSTRUCTION,
    repo_files={
        "crucible/__init__.py": INIT_PY,
        "crucible/bench.py": BENCH_PY,
        "crucible/spectrometer.py": SPECTROMETER_PY,
        "crucible/heats.py": HEATS_PY,
        "crucible/specs.py": SPECS_PY,
        "crucible/grading.py": GRADING_PY,
        "crucible/blending.py": BLENDING_PY,
        "crucible/recalibrate.py": RECALIBRATE_PY,
        "crucible/certificates.py": CERTIFICATES_PY,
        "tests/__init__.py": "",
        "tests/test_crucible.py": TESTS_PY,
        "README.md": README_MD,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
