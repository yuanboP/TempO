import sys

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
