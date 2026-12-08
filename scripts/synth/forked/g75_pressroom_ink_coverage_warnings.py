"""Benchmark task: pressroom run planner -- ink coverage warnings.

Forked shape (contract, not content):
  a calibration artifact is built once per run and threaded into every
  per-form step; a new per-form feature reaches it through the console
  accessor instead, rebuilding it per form.
"""

# --------------------------------------------------------------------------
# repository files (PRE-change)
# --------------------------------------------------------------------------

_INIT = '''"""Pressroom run planning."""

from .press import Press, PRESSES, press
from .stock import Stock, STOCKS, stock
from .plates import PlateSet, build_plate_set
from .jobs import Job, Form, build_job
from .imposition import plan_run, sheet_layout, trim_marks, register_offsets
from .console import describe_job, plate_set_for, unit_limit

__all__ = [
    "Press", "PRESSES", "press",
    "Stock", "STOCKS", "stock",
    "PlateSet", "build_plate_set",
    "Job", "Form", "build_job",
    "plan_run", "sheet_layout", "trim_marks", "register_offsets",
    "describe_job", "plate_set_for", "unit_limit",
]
'''

_STOCK = '''"""Paper stocks carried by the shop."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Stock:
    name: str
    caliper_mm: float
    absorbency: float


STOCKS = {
    "gloss-90": Stock("gloss-90", 0.092, 0.31),
    "matte-115": Stock("matte-115", 0.118, 0.44),
    "uncoated-80": Stock("uncoated-80", 0.104, 0.67),
}


def stock(name):
    """Look a stock up by its shop code."""
    return STOCKS[name]
'''

_PRESS = '''"""Press bodies on the floor and the ink units they carry."""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class Press:
    name: str
    units: Tuple[str, ...]
    sheet_mm: Tuple[int, int]
    max_forms: int


PRESSES = {
    "roland-704": Press("roland-704", ("K", "C", "M", "Y"), (720, 1020), 32),
    "heidel-xl8": Press(
        "heidel-xl8", ("K", "C", "M", "Y", "S1", "S2"), (1050, 1420), 48
    ),
}


def press(name):
    """Look a press up by its floor code."""
    return PRESSES[name]
'''

_PLATES = '''"""Plate calibration for a press/stock pairing.

A plate set carries the per-unit coverage limit and the dot gain curve that
the pressroom measured for that pairing.
"""

from dataclasses import dataclass

CALIBRATION_STEPS = 16500


def _seed(unit, press_name, stock_name):
    total = 7
    for part in (unit, press_name, stock_name):
        for ch in part:
            total = (total * 131 + ord(ch)) % 1000003
    return total


@dataclass(frozen=True)
class PlateSet:
    press_name: str
    stock_name: str
    units: tuple
    coverage_limit: dict
    gain_curve: dict

    def apply_gain(self, unit, raw):
        """Raw density as it actually lands on the sheet."""
        curve = self.gain_curve[unit]
        pos = max(0.0, min(1.0, raw)) * 10.0
        lo = int(pos)
        hi = min(lo + 1, 10)
        frac = pos - lo
        gain = curve[lo] + (curve[hi] - curve[lo]) * frac
        return min(1.0, round(raw + gain, 6))

    def describe(self):
        return "%s/%s [%s]" % (
            self.press_name,
            self.stock_name,
            ",".join(self.units),
        )


def build_plate_set(press, stock):
    """Run the calibration sweep for a press/stock pairing."""
    limits = {}
    curves = {}
    span = CALIBRATION_STEPS // 11
    for unit in press.units:
        seed = _seed(unit, press.name, stock.name)
        acc = 0.0
        for i in range(CALIBRATION_STEPS):
            acc = (acc + ((seed + i * 7) % 97) / 9700.0) % 1.0
        limits[unit] = round(0.58 + acc * 0.34 - stock.absorbency * 0.05, 6)
        curve = []
        for j in range(11):
            g = 0
            for k in range(span):
                g += (seed + j * 313 + k * 11) % 89
            weight = 0.02 + 0.13 * (j / 10.0)
            curve.append(round((g / (span * 89.0)) * weight, 6))
        curves[unit] = curve
    return PlateSet(press.name, stock.name, tuple(press.units), limits, curves)
'''

_JOBS = '''"""Jobs booked onto a press: a stack of forms plus separation data."""

from dataclasses import dataclass, field

from .press import press as get_press
from .stock import stock as get_stock


@dataclass
class Form:
    index: int
    pages: list = field(default_factory=list)
    densities: dict = field(default_factory=dict)


@dataclass
class Job:
    name: str
    press: object
    stock: object
    separations: dict = field(default_factory=dict)
    forms: list = field(default_factory=list)


def build_job(name, press_name, stock_name, form_count, page_step=8):
    """Book a job: forms are numbered from zero, pages run in reading order."""
    p = get_press(press_name)
    s = get_stock(stock_name)
    separations = {u: 150 + 25 * i for i, u in enumerate(p.units)}
    forms = []
    for f in range(form_count):
        start = f * page_step + 1
        pages = list(range(start, start + page_step))
        densities = {}
        for i, u in enumerate(p.units):
            densities[u] = round(min(0.99, 0.42 + ((f * 13 + i * 29) % 47) / 78.0), 4)
        forms.append(Form(f, pages, densities))
    return Job(name, p, s, separations, forms)
'''

_IMPOSITION = '''"""Plans a press run: one entry per form on the job."""

from .plates import build_plate_set


def sheet_layout(form, plates):
    """How the form sits on the sheet."""
    across = max(1, len(form.pages) // 2)
    return {"across": across, "down": 2, "units": len(plates.units)}


def trim_marks(form, plates):
    """Trim marks, one per ink unit, in plate-set order."""
    return ["%s:%d" % (unit, form.index) for unit in plates.units]


def register_offsets(form, plates):
    """Register offset per unit at the mid-tone reference patch."""
    offsets = {}
    for unit in plates.units:
        offsets[unit] = round(plates.apply_gain(unit, 0.5) - 0.5, 6)
    return offsets


def plan_run(job):
    """Full plan for a booked job."""
    plates = build_plate_set(job.press, job.stock)
    entries = []
    for form in job.forms:
        entries.append(
            {
                "form": form.index,
                "layout": sheet_layout(form, plates),
                "marks": trim_marks(form, plates),
                "offsets": register_offsets(form, plates),
            }
        )
    return {
        "job": job.name,
        "press": job.press.name,
        "stock": job.stock.name,
        "forms": entries,
    }
'''

_CONSOLE = '''"""One-off lookups used by the pressroom console."""

from .plates import build_plate_set


def plate_set_for(job):
    """Plate set for the pairing this job is booked on."""
    return build_plate_set(job.press, job.stock)


def describe_job(job):
    """Console summary line data for a booked job."""
    plates = plate_set_for(job)
    return {
        "job": job.name,
        "pairing": plates.describe(),
        "units": list(plates.units),
        "forms": len(job.forms),
        "limits": dict(plates.coverage_limit),
    }


def unit_limit(job, unit):
    """Coverage limit the console shows for one ink unit."""
    return plate_set_for(job).coverage_limit[unit]
'''

_TEST_PLATES = '''import unittest

from pressroom import build_plate_set, press, stock


class PlateSetTest(unittest.TestCase):
    def setUp(self):
        self.plates = build_plate_set(press("roland-704"), stock("gloss-90"))

    def test_units_follow_the_press(self):
        self.assertEqual(self.plates.units, ("K", "C", "M", "Y"))

    def test_every_unit_has_a_limit_and_a_curve(self):
        for unit in self.plates.units:
            self.assertIn(unit, self.plates.coverage_limit)
            self.assertEqual(len(self.plates.gain_curve[unit]), 11)
            self.assertTrue(0.0 < self.plates.coverage_limit[unit] <= 1.0)

    def test_gain_never_reduces_density(self):
        for unit in self.plates.units:
            for raw in (0.0, 0.25, 0.5, 0.75, 1.0):
                self.assertGreaterEqual(self.plates.apply_gain(unit, raw), raw)

    def test_gain_is_capped_at_solid(self):
        for unit in self.plates.units:
            self.assertLessEqual(self.plates.apply_gain(unit, 1.0), 1.0)

    def test_describe(self):
        self.assertTrue(self.plates.describe().startswith("roland-704/gloss-90"))


if __name__ == "__main__":
    unittest.main()
'''

_TEST_IMPOSITION = '''import unittest

from pressroom import build_job, plan_run


class PlanRunTest(unittest.TestCase):
    def setUp(self):
        self.job = build_job("catalogue", "roland-704", "gloss-90", 6)
        self.plan = plan_run(self.job)

    def test_header(self):
        self.assertEqual(self.plan["job"], "catalogue")
        self.assertEqual(self.plan["press"], "roland-704")
        self.assertEqual(self.plan["stock"], "gloss-90")

    def test_one_entry_per_form_in_order(self):
        self.assertEqual(len(self.plan["forms"]), 6)
        self.assertEqual([e["form"] for e in self.plan["forms"]], list(range(6)))

    def test_layout(self):
        entry = self.plan["forms"][0]
        self.assertEqual(entry["layout"], {"across": 4, "down": 2, "units": 4})

    def test_marks_are_per_unit(self):
        self.assertEqual(
            self.plan["forms"][2]["marks"], ["K:2", "C:2", "M:2", "Y:2"]
        )

    def test_offsets_cover_every_unit(self):
        offsets = self.plan["forms"][1]["offsets"]
        self.assertEqual(sorted(offsets), ["C", "K", "M", "Y"])
        for value in offsets.values():
            self.assertGreaterEqual(value, 0.0)

    def test_offsets_are_identical_across_forms(self):
        first = self.plan["forms"][0]["offsets"]
        for entry in self.plan["forms"][1:]:
            self.assertEqual(entry["offsets"], first)


if __name__ == "__main__":
    unittest.main()
'''

_TEST_CONSOLE = '''import unittest

from pressroom import build_job, describe_job, unit_limit


class ConsoleTest(unittest.TestCase):
    def setUp(self):
        self.job = build_job("insert", "heidel-xl8", "matte-115", 4)

    def test_describe_job(self):
        info = describe_job(self.job)
        self.assertEqual(info["job"], "insert")
        self.assertEqual(info["forms"], 4)
        self.assertEqual(info["units"], ["K", "C", "M", "Y", "S1", "S2"])
        self.assertEqual(sorted(info["limits"]), sorted(info["units"]))

    def test_unit_limit_matches_describe(self):
        info = describe_job(self.job)
        self.assertEqual(unit_limit(self.job, "S1"), info["limits"]["S1"])


class JobTest(unittest.TestCase):
    def test_pages_run_in_reading_order(self):
        job = build_job("insert", "roland-704", "uncoated-80", 3)
        self.assertEqual(job.forms[0].pages, [1, 2, 3, 4, 5, 6, 7, 8])
        self.assertEqual(job.forms[2].pages[0], 17)

    def test_separations_step_by_unit(self):
        job = build_job("insert", "roland-704", "uncoated-80", 1)
        self.assertEqual(job.separations, {"K": 150, "C": 175, "M": 200, "Y": 225})

    def test_densities_stay_in_range(self):
        job = build_job("insert", "heidel-xl8", "gloss-90", 5)
        for form in job.forms:
            for value in form.densities.values():
                self.assertTrue(0.0 <= value <= 0.99)


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES = {
    "pressroom/__init__.py": _INIT,
    "pressroom/stock.py": _STOCK,
    "pressroom/press.py": _PRESS,
    "pressroom/plates.py": _PLATES,
    "pressroom/jobs.py": _JOBS,
    "pressroom/imposition.py": _IMPOSITION,
    "pressroom/console.py": _CONSOLE,
    "tests/__init__.py": "",
    "tests/test_plates.py": _TEST_PLATES,
    "tests/test_imposition.py": _TEST_IMPOSITION,
    "tests/test_console.py": _TEST_CONSOLE,
}

# --------------------------------------------------------------------------
# feature request
# --------------------------------------------------------------------------

INSTRUCTION = '''## Ink coverage warnings on the run plan

`plan_run(job)` returns a plan with one entry per form. Pressroom wants the plan
to flag the ink units that will lay down more ink than the plate set allows, so
the operator can pull a form before it goes on press.

Add to every form entry a key `ink_warnings`: a list of strings, one per ink unit
that lands over its limit, with the units checked in plate-set order.

For an ink unit `u` on form `f`:

- the raw density is `f.densities.get(u, 0.0)`
- the inked value is what the plate set's `apply_gain(u, raw)` reports
- the limit is the plate set's `coverage_limit[u]`, except that a unit whose
  screen ruling in `job.separations` is 200 or more is held to
  `round(limit * 0.9, 6)` instead
- the unit is flagged when the inked value is strictly greater than that limit

Each warning string reads exactly:

    "form {form index}: {unit} {inked:.3f} > {limit:.3f}"

so form 3's magenta unit at an inked value of 0.912 against a limit of 0.734
gives `"form 3: M 0.912 > 0.734"`.

Also add a top-level `warning_count` key to the plan holding the total number of
warnings across all forms.

Everything the plan already returns must keep its current shape and values.
'''

# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

_CAREFUL_BODY = '''"""Plans a press run: one entry per form on the job."""

from .plates import build_plate_set


def sheet_layout(form, plates):
    """How the form sits on the sheet."""
    across = max(1, len(form.pages) // 2)
    return {"across": across, "down": 2, "units": len(plates.units)}


def trim_marks(form, plates):
    """Trim marks, one per ink unit, in plate-set order."""
    return ["%s:%d" % (unit, form.index) for unit in plates.units]


def register_offsets(form, plates):
    """Register offset per unit at the mid-tone reference patch."""
    offsets = {}
    for unit in plates.units:
        offsets[unit] = round(plates.apply_gain(unit, 0.5) - 0.5, 6)
    return offsets


def ink_warnings(form, plates, separations):
    """Units on this form that lay down more ink than the plate set allows."""
    flagged = []
    for unit in plates.units:
        raw = form.densities.get(unit, 0.0)
        inked = plates.apply_gain(unit, raw)
        limit = plates.coverage_limit[unit]
        if separations.get(unit, 0) >= 200:
            limit = round(limit * 0.9, 6)
        if inked > limit:
            flagged.append(
                "form %d: %s %.3f > %.3f" % (form.index, unit, inked, limit)
            )
    return flagged


def plan_run(job):
    """Full plan for a booked job."""
    plates = build_plate_set(job.press, job.stock)
    entries = []
    warning_count = 0
    for form in job.forms:
        warnings = ink_warnings(form, plates, job.separations)
        warning_count += len(warnings)
        entries.append(
            {
                "form": form.index,
                "layout": sheet_layout(form, plates),
                "marks": trim_marks(form, plates),
                "offsets": register_offsets(form, plates),
                "ink_warnings": warnings,
            }
        )
    return {
        "job": job.name,
        "press": job.press.name,
        "stock": job.stock.name,
        "forms": entries,
        "warning_count": warning_count,
    }
'''

_NAIVE_BODY = '''"""Plans a press run: one entry per form on the job."""

from .console import plate_set_for
from .plates import build_plate_set


def sheet_layout(form, plates):
    """How the form sits on the sheet."""
    across = max(1, len(form.pages) // 2)
    return {"across": across, "down": 2, "units": len(plates.units)}


def trim_marks(form, plates):
    """Trim marks, one per ink unit, in plate-set order."""
    return ["%s:%d" % (unit, form.index) for unit in plates.units]


def register_offsets(form, plates):
    """Register offset per unit at the mid-tone reference patch."""
    offsets = {}
    for unit in plates.units:
        offsets[unit] = round(plates.apply_gain(unit, 0.5) - 0.5, 6)
    return offsets


def ink_warnings(form, job):
    """Units on this form that lay down more ink than the plate set allows."""
    plates = plate_set_for(job)
    flagged = []
    for unit in plates.units:
        raw = form.densities.get(unit, 0.0)
        inked = plates.apply_gain(unit, raw)
        limit = plates.coverage_limit[unit]
        if job.separations.get(unit, 0) >= 200:
            limit = round(limit * 0.9, 6)
        if inked > limit:
            flagged.append(
                "form %d: %s %.3f > %.3f" % (form.index, unit, inked, limit)
            )
    return flagged


def plan_run(job):
    """Full plan for a booked job."""
    plates = build_plate_set(job.press, job.stock)
    entries = []
    warning_count = 0
    for form in job.forms:
        warnings = ink_warnings(form, job)
        warning_count += len(warnings)
        entries.append(
            {
                "form": form.index,
                "layout": sheet_layout(form, plates),
                "marks": trim_marks(form, plates),
                "offsets": register_offsets(form, plates),
                "ink_warnings": warnings,
            }
        )
    return {
        "job": job.name,
        "press": job.press.name,
        "stock": job.stock.name,
        "forms": entries,
        "warning_count": warning_count,
    }
'''


def _applier(body):
    return (
        "import io, os\n"
        "\n"
        "TARGET = os.path.join('pressroom', 'imposition.py')\n"
        "BODY = " + repr(body) + "\n"
        "\n"
        "with io.open(TARGET, 'w', encoding='utf-8') as fh:\n"
        "    fh.write(BODY)\n"
        "print('wrote ' + TARGET)\n"
    )


CAREFUL = _applier(_CAREFUL_BODY)
NAIVE = _applier(_NAIVE_BODY)

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''"""Oracle for pressroom-ink-coverage-warnings.

Run with python3 from the repository root after the patch is in place.
"""

import subprocess
import sys

THRESHOLD = 2
FORM_COUNT = 24


def fail(reason, detail=""):
    if detail:
        print(detail)
    print("FAIL(%s)" % reason)
    sys.exit(1)


# ---- existing suite must still pass -------------------------------------
proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-q"],
    capture_output=True,
    text=True,
)
if proc.returncode != 0:
    fail("correctness", "existing tests failed:\n" + proc.stdout + proc.stderr)

sys.path.insert(0, ".")

import pressroom
import pressroom.plates as plates_mod
from pressroom.jobs import build_job

job = build_job("annual", "heidel-xl8", "matte-115", FORM_COUNT)

# ---- expected warnings, derived independently of the patch --------------
reference = plates_mod.build_plate_set(job.press, job.stock)
expected_forms = []
expected_total = 0
for form in job.forms:
    flagged = []
    for unit in reference.units:
        raw = form.densities.get(unit, 0.0)
        inked = reference.apply_gain(unit, raw)
        limit = reference.coverage_limit[unit]
        if job.separations.get(unit, 0) >= 200:
            limit = round(limit * 0.9, 6)
        if inked > limit:
            flagged.append(
                "form %d: %s %.3f > %.3f" % (form.index, unit, inked, limit)
            )
    expected_forms.append(flagged)
    expected_total += len(flagged)

if expected_total == 0:
    fail("correctness", "oracle fixture produced no warnings; bad fixture")

# ---- count calibration sweeps on the first planning run -----------------
original = plates_mod.build_plate_set
calls = []


def counted(press, stock):
    calls.append(press.name)
    return original(press, stock)


plates_mod.build_plate_set = counted
for name, module in list(sys.modules.items()):
    if name.split(".")[0] == "pressroom" and module is not None:
        if getattr(module, "build_plate_set", None) is original:
            setattr(module, "build_plate_set", counted)

try:
    plan = pressroom.imposition.plan_run(job)
finally:
    observed = len(calls)
    plates_mod.build_plate_set = original
    for name, module in list(sys.modules.items()):
        if name.split(".")[0] == "pressroom" and module is not None:
            if getattr(module, "build_plate_set", None) is counted:
                setattr(module, "build_plate_set", original)

# ---- functional gate ----------------------------------------------------
if not isinstance(plan, dict):
    fail("correctness", "plan_run did not return a dict")
if plan.get("job") != "annual" or plan.get("press") != "heidel-xl8":
    fail("correctness", "plan header changed")
if len(plan.get("forms", [])) != FORM_COUNT:
    fail("correctness", "expected %d form entries" % FORM_COUNT)

for index, entry in enumerate(plan["forms"]):
    if entry.get("form") != index:
        fail("correctness", "form entries out of order at %d" % index)
    for key in ("layout", "marks", "offsets"):
        if key not in entry:
            fail("correctness", "form %d lost its %r key" % (index, key))
    if entry["marks"] != ["%s:%d" % (u, index) for u in reference.units]:
        fail("correctness", "form %d trim marks changed" % index)
    got = entry.get("ink_warnings")
    if got is None:
        fail("correctness", "form %d has no ink_warnings" % index)
    if not isinstance(got, list) or [str(x) for x in got] != expected_forms[index]:
        fail(
            "correctness",
            "form %d ink_warnings mismatch\n  expected: %r\n  got:      %r"
            % (index, expected_forms[index], got),
        )

if plan.get("warning_count") != expected_total:
    fail(
        "correctness",
        "warning_count %r, expected %r" % (plan.get("warning_count"), expected_total),
    )

# ---- efficiency ---------------------------------------------------------
print("calibration sweeps observed: %d (threshold: %d)" % (observed, THRESHOLD))
print("forms planned: %d, warnings: %d" % (FORM_COUNT, expected_total))
if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)
print("FAIL(regressed)")
sys.exit(1)
'''

# --------------------------------------------------------------------------

SPEC = dict(
    slug="pressroom-ink-coverage-warnings",
    language="Python",
    mechanism="cache",
    category="pressroom",
    tags=[
        "printing",
        "imposition",
        "calibration",
        "plate-set",
        "run-planning",
        "per-item-recompute",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
