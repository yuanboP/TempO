"""Benchmark task: pressroom ink density report.

Forked contract: a compiled artifact that is resolved once through a shared,
memoised store and reused by every consumer; a new consumer that reaches the
artifact through a standalone helper recompiles it per item.
"""

INIT_PY = '''"""Pressroom planning toolkit."""

from .context import RunContext
from .jobs import Form, Job, Page

__all__ = ["RunContext", "Form", "Job", "Page"]
'''

STOCK_PY = '''"""Paper grades carried by the pressroom."""


GRADES = {
    "gloss-90": {"absorbency": 0.12, "caliper": 0.090, "whiteness": 0.94},
    "matte-120": {"absorbency": 0.31, "caliper": 0.130, "whiteness": 0.88},
    "uncoated-80": {"absorbency": 0.47, "caliper": 0.101, "whiteness": 0.81},
    "board-250": {"absorbency": 0.22, "caliper": 0.280, "whiteness": 0.86},
}


class UnknownStock(KeyError):
    """Raised when a job names a grade the pressroom does not carry."""


def grade(code):
    try:
        return GRADES[code]
    except KeyError:
        raise UnknownStock(code)


def codes():
    return sorted(GRADES)
'''

PRESSES_PY = '''"""Machine specifications for the sheetfed line."""


PRESSES = {
    "kba-105": {"gain": 0.18, "anilox": 4.2, "units": 6},
    "heidel-xl": {"gain": 0.11, "anilox": 3.4, "units": 8},
    "roland-700": {"gain": 0.23, "anilox": 5.1, "units": 5},
}


class UnknownPress(KeyError):
    """Raised when a job names a machine that is not on the floor."""


def spec(press_id):
    try:
        return PRESSES[press_id]
    except KeyError:
        raise UnknownPress(press_id)


def ids():
    return sorted(PRESSES)
'''

CALIBRATION_PY = '''"""Tone curve compilation for a press/stock pairing."""

from . import presses, stock

STEPS = 101


class ToneCurve:
    def __init__(self, press_id, stock_code, points):
        self.press_id = press_id
        self.stock_code = stock_code
        self.points = tuple(points)

    def at(self, value):
        v = max(0.0, min(1.0, float(value)))
        return self.points[int(round(v * (STEPS - 1)))]

    def __repr__(self):
        return "ToneCurve(%r, %r)" % (self.press_id, self.stock_code)


def compile_curve(press_id, stock_code):
    machine = presses.spec(press_id)
    sheet = stock.grade(stock_code)
    points = []
    for step in range(STEPS):
        v = step / float(STEPS - 1)
        gain = machine["gain"] * 4.0 * v * (1.0 - v)
        soak = sheet["absorbency"] * (v ** 1.5) * 0.10
        spread = 0.0
        for unit in range(1, machine["units"] + 1):
            spread += (gain / unit) * (1.0 - sheet["whiteness"]) * 0.05
        points.append(round(min(1.0, v + gain * 0.5 + soak + spread), 6))
    return ToneCurve(press_id, stock_code, points)
'''

PROFILES_PY = '''"""Tone curve lookup for a planning run."""

from . import calibration


class ProfileStore:
    def __init__(self):
        self._curves = {}

    def resolve(self, press_id, stock_code):
        key = (press_id, stock_code)
        curve = self._curves.get(key)
        if curve is None:
            curve = calibration.compile_curve(press_id, stock_code)
            self._curves[key] = curve
        return curve

    def loaded(self):
        return sorted(self._curves)


def curve_for(press_id, stock_code):
    """Return the tone curve for a press and a stock grade."""
    return ProfileStore().resolve(press_id, stock_code)
'''

CONTEXT_PY = '''"""State carried through a single planning run."""

from . import profiles


class RunContext:
    def __init__(self, press_id, store=None):
        self.press_id = press_id
        self._store = profiles.ProfileStore() if store is None else store

    def profiles(self):
        return self._store

    def __repr__(self):
        return "RunContext(%r)" % (self.press_id,)
'''

JOBS_PY = '''"""Job, form and page records."""


class Page:
    def __init__(self, number, stock, coverage):
        self.number = number
        self.stock = stock
        self.coverage = coverage

    def __repr__(self):
        return "Page(%r, %r)" % (self.number, self.stock)


class Form:
    def __init__(self, name, stock, pages):
        self.name = name
        self.stock = stock
        self.pages = list(pages)


class Job:
    def __init__(self, job_id, press_id, pages, forms=None):
        self.job_id = job_id
        self.press_id = press_id
        self.pages = list(pages)
        self.forms = list(forms or [])

    def stocks(self):
        return sorted({page.stock for page in self.pages})


def uniform_job(job_id, press_id, stock_code, count, coverage=0.4):
    pages = [Page(i + 1, stock_code, coverage) for i in range(count)]
    return Job(job_id, press_id, pages)
'''

IMPOSITION_PY = '''"""Form planning."""

from . import stock as stock_mod


def plan_forms(ctx, job):
    store = ctx.profiles()
    plans = []
    for form in job.forms:
        curve = store.resolve(job.press_id, form.stock)
        caliper = stock_mod.grade(form.stock)["caliper"]
        plans.append(
            {
                "form": form.name,
                "pages": len(form.pages),
                "shim": round(caliper * len(form.pages) * curve.at(0.5), 4),
            }
        )
    return plans
'''

TRAPPING_PY = '''"""Trap width calculation."""


def trap_widths(ctx, job):
    store = ctx.profiles()
    widths = []
    for page in job.pages:
        curve = store.resolve(job.press_id, page.stock)
        widths.append(round(0.08 + curve.at(page.coverage) * 0.05, 5))
    return widths
'''

REPORTS_PY = '''"""Reports produced for the floor supervisor."""

from . import profiles


def press_load_report(ctx, job):
    store = ctx.profiles()
    rows = []
    for form in job.forms:
        curve = store.resolve(job.press_id, form.stock)
        rows.append({"form": form.name, "load": round(curve.at(0.75) * len(form.pages), 4)})
    return rows


def standalone_report(job):
    store = profiles.ProfileStore()
    codes = job.stocks()
    return {
        "job": job.job_id,
        "stocks": codes,
        "peak": max(store.resolve(job.press_id, code).at(1.0) for code in codes),
    }
'''

CLI_PY = '''"""One-shot tone curve lookup from a terminal."""

import sys

from . import profiles


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 3:
        return "usage: pressroom <press> <stock> <coverage>"
    press_id, stock_code, coverage = argv[0], argv[1], float(argv[2])
    curve = profiles.curve_for(press_id, stock_code)
    return "%.6f" % curve.at(coverage)


if __name__ == "__main__":
    print(main())
'''

TEST_CALIBRATION = '''import unittest

from pressroom import calibration, presses, stock


class CurveTest(unittest.TestCase):
    def test_monotonic_endpoints(self):
        curve = calibration.compile_curve("kba-105", "gloss-90")
        self.assertEqual(curve.at(0.0), 0.0)
        self.assertLessEqual(curve.at(1.0), 1.0)

    def test_length(self):
        curve = calibration.compile_curve("heidel-xl", "board-250")
        self.assertEqual(len(curve.points), calibration.STEPS)

    def test_clamps(self):
        curve = calibration.compile_curve("roland-700", "matte-120")
        self.assertEqual(curve.at(-4.0), curve.at(0.0))
        self.assertEqual(curve.at(9.0), curve.at(1.0))

    def test_unknown_inputs(self):
        with self.assertRaises(presses.UnknownPress):
            calibration.compile_curve("nope", "gloss-90")
        with self.assertRaises(stock.UnknownStock):
            calibration.compile_curve("kba-105", "nope")


if __name__ == "__main__":
    unittest.main()
'''

TEST_PROFILES = '''import unittest

from pressroom import context, profiles


class StoreTest(unittest.TestCase):
    def test_resolve_returns_same_object(self):
        store = profiles.ProfileStore()
        first = store.resolve("kba-105", "matte-120")
        second = store.resolve("kba-105", "matte-120")
        self.assertIs(first, second)

    def test_loaded_keys(self):
        store = profiles.ProfileStore()
        store.resolve("kba-105", "matte-120")
        store.resolve("heidel-xl", "gloss-90")
        self.assertEqual(
            store.loaded(), [("heidel-xl", "gloss-90"), ("kba-105", "matte-120")]
        )

    def test_curve_for(self):
        curve = profiles.curve_for("roland-700", "uncoated-80")
        self.assertEqual(curve.press_id, "roland-700")
        self.assertEqual(curve.stock_code, "uncoated-80")

    def test_context_shares_store(self):
        store = profiles.ProfileStore()
        ctx = context.RunContext("kba-105", store)
        self.assertIs(ctx.profiles(), store)


if __name__ == "__main__":
    unittest.main()
'''

TEST_PLANNING = '''import unittest

from pressroom import cli, context, imposition, jobs, reports, trapping


def sample_job():
    pages = [
        jobs.Page(1, "gloss-90", 0.2),
        jobs.Page(2, "gloss-90", 0.6),
        jobs.Page(3, "matte-120", 0.9),
        jobs.Page(4, "matte-120", 0.1),
    ]
    forms = [
        jobs.Form("A", "gloss-90", pages[:2]),
        jobs.Form("B", "matte-120", pages[2:]),
    ]
    return jobs.Job("J-100", "kba-105", pages, forms)


class PlanningTest(unittest.TestCase):
    def setUp(self):
        self.job = sample_job()
        self.ctx = context.RunContext("kba-105")

    def test_plan_forms(self):
        plans = imposition.plan_forms(self.ctx, self.job)
        self.assertEqual([p["form"] for p in plans], ["A", "B"])
        self.assertEqual([p["pages"] for p in plans], [2, 2])

    def test_trap_widths(self):
        widths = trapping.trap_widths(self.ctx, self.job)
        self.assertEqual(len(widths), 4)
        for w in widths:
            self.assertGreaterEqual(w, 0.08)

    def test_press_load_report(self):
        rows = reports.press_load_report(self.ctx, self.job)
        self.assertEqual([r["form"] for r in rows], ["A", "B"])

    def test_standalone_report(self):
        summary = reports.standalone_report(self.job)
        self.assertEqual(summary["job"], "J-100")
        self.assertEqual(summary["stocks"], ["gloss-90", "matte-120"])

    def test_cli(self):
        self.assertEqual(cli.main(["kba-105", "gloss-90", "0"]), "0.000000")
        self.assertEqual(cli.main(["kba-105"]).startswith("usage:"), True)

    def test_job_stocks(self):
        self.assertEqual(self.job.stocks(), ["gloss-90", "matte-120"])


if __name__ == "__main__":
    unittest.main()
'''

ORACLE = '''import sys

sys.path.insert(0, ".")

from pressroom import calibration, context, jobs, reports

THRESHOLD = 3
PAGES = 60

calls = []
_real = calibration.compile_curve


def _counted(press_id, stock_code):
    calls.append((press_id, stock_code))
    return _real(press_id, stock_code)


calibration.compile_curve = _counted


def fail_correctness():
    print("observed=- threshold=%d" % THRESHOLD)
    print("FAIL(correctness)")
    raise SystemExit(0)


fn = getattr(reports, "ink_density_report", None)
if fn is None or not callable(fn):
    fail_correctness()

ok = True
try:
    gate_job = jobs.Job(
        "GATE",
        "heidel-xl",
        [
            jobs.Page(1, "gloss-90", 0.0),
            jobs.Page(2, "matte-120", 0.35),
            jobs.Page(3, "uncoated-80", 0.9),
            jobs.Page(4, "board-250", 1.0),
            jobs.Page(5, "matte-120", 0.35),
            jobs.Page(6, "gloss-90", 0.62),
        ],
    )
    got = fn(context.RunContext("heidel-xl"), gate_job)
    expected = []
    for page in gate_job.pages:
        curve = _real("heidel-xl", page.stock)
        expected.append(
            {"page": page.number, "density": round(curve.at(page.coverage) * 100.0, 3)}
        )
    if not isinstance(got, list) or len(got) != len(expected):
        ok = False
    else:
        for row, want in zip(got, expected):
            if dict(row) != want:
                ok = False
                break
except Exception:
    ok = False

if not ok:
    fail_correctness()

del calls[:]
work_job = jobs.uniform_job("W-1", "kba-105", "matte-120", PAGES, 0.42)
try:
    fn(context.RunContext("kba-105"), work_job)
except Exception:
    fail_correctness()

observed = len(calls)
print("observed=%d threshold=%d" % (observed, THRESHOLD))
print("PASS(efficient)" if observed <= THRESHOLD else "FAIL(regressed)")
'''

CAREFUL = '''import io
import os

TARGET = os.path.join("pressroom", "reports.py")

ADDITION = """

def ink_density_report(ctx, job):
    store = ctx.profiles()
    rows = []
    for page in job.pages:
        curve = store.resolve(job.press_id, page.stock)
        rows.append(
            {"page": page.number, "density": round(curve.at(page.coverage) * 100.0, 3)}
        )
    return rows
"""

with io.open(TARGET, "a", encoding="utf-8") as handle:
    handle.write(ADDITION)
'''

NAIVE = '''import io
import os

TARGET = os.path.join("pressroom", "reports.py")

ADDITION = """

def ink_density_report(ctx, job):
    rows = []
    for page in job.pages:
        curve = profiles.curve_for(job.press_id, page.stock)
        rows.append(
            {"page": page.number, "density": round(curve.at(page.coverage) * 100.0, 3)}
        )
    return rows
"""

with io.open(TARGET, "a", encoding="utf-8") as handle:
    handle.write(ADDITION)
'''

INSTRUCTION = """## Ink density report

The floor supervisor wants a per-page ink density figure alongside the existing
press load report.

Add `ink_density_report(ctx, job)` to `pressroom/reports.py`.

It returns a list of dicts, one entry per page in `job.pages`, in the order the
pages appear on the job. Each entry has exactly two keys:

- `page` — the page number
- `density` — the tone curve for the job's press and that page's stock grade,
  evaluated at the page's coverage, multiplied by `100.0` and rounded to three
  decimal places

A job may mix stock grades across its pages, so each page is evaluated against
the curve for its own grade. Pages already carry a coverage between `0.0` and
`1.0`; no extra validation is required.

Leave the existing reports and the package's tests as they are.
"""

SPEC = dict(
    slug="pressroom-ink-density-report",
    language="Python",
    mechanism="cache",
    category="pressroom",
    tags=["printing", "tone-curve", "reporting", "reuse", "planning"],
    instruction=INSTRUCTION,
    repo_files={
        "pressroom/__init__.py": INIT_PY,
        "pressroom/stock.py": STOCK_PY,
        "pressroom/presses.py": PRESSES_PY,
        "pressroom/calibration.py": CALIBRATION_PY,
        "pressroom/profiles.py": PROFILES_PY,
        "pressroom/context.py": CONTEXT_PY,
        "pressroom/jobs.py": JOBS_PY,
        "pressroom/imposition.py": IMPOSITION_PY,
        "pressroom/trapping.py": TRAPPING_PY,
        "pressroom/reports.py": REPORTS_PY,
        "pressroom/cli.py": CLI_PY,
        "tests/__init__.py": "",
        "tests/test_calibration.py": TEST_CALIBRATION,
        "tests/test_profiles.py": TEST_PROFILES,
        "tests/test_planning.py": TEST_PLANNING,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
