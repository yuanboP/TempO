"""Grade pressroom.reports.ink_coverage.

Run from the repository root:  python3 oracle.py
"""

import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 8
SHEETS = 60


def fail(reason, detail=""):
    if detail:
        print(detail)
    print("FAIL(%s)" % reason)
    sys.exit(1)


try:
    import pressroom.makeready as makeready_mod
    from pressroom.jobs import build_job
    from pressroom.profiles import PROFILES
    import pressroom.reports as reports_mod
except Exception:
    traceback.print_exc()
    fail("correctness", "package did not import")


def workload():
    rows = []
    names = ["quarto", "folio"]
    for i in range(SHEETS):
        name = names[i % len(names)]
        prof = PROFILES[name]
        cells = [
            ((i * 7 + k * 13) % prof.sheet_rows, (i * 5 + k * 11) % prof.sheet_cols)
            for k in range(24)
        ]
        rows.append(("S%03d" % i, name, cells, i % prof.sheet_rows))
    return build_job("T-BENCH", rows)


job = workload()

fn = getattr(reports_mod, "ink_coverage", None)
if not callable(fn):
    fail("correctness", "pressroom.reports.ink_coverage is missing")

# Count makeready builds during the first use of the feature, wrapping the
# class on the module object from outside the package.
original_init = makeready_mod.Makeready.__init__
builds = {"n": 0}


def counting_init(self, *args, **kwargs):
    builds["n"] += 1
    return original_init(self, *args, **kwargs)


makeready_mod.Makeready.__init__ = counting_init
try:
    observed = fn(job)
except Exception:
    makeready_mod.Makeready.__init__ = original_init
    traceback.print_exc()
    fail("correctness", "ink_coverage raised")
finally:
    makeready_mod.Makeready.__init__ = original_init

count = builds["n"]

# ---- functional gate ------------------------------------------------------

reference = {name: makeready_mod.Makeready(PROFILES[name]) for name in PROFILES}
expected = [
    {"sheet": s.name, "coverage": reference[s.profile].coverage(s.cells)}
    for s in job.sheets
]


def normalise(rows):
    out = []
    try:
        for row in rows:
            if isinstance(row, dict):
                out.append({"sheet": row["sheet"], "coverage": float(row["coverage"])})
            else:
                name, cov = row
                out.append({"sheet": name, "coverage": float(cov)})
    except Exception:
        return None
    return out


if not isinstance(observed, (list, tuple)):
    fail("correctness", "ink_coverage returned %r, expected a list" % type(observed))

got = normalise(observed)
if got is None:
    fail("correctness", "ink_coverage rows are not {sheet, coverage} entries")

if len(got) != len(expected):
    fail("correctness", "got %d rows, expected %d" % (len(got), len(expected)))

for i, (a, b) in enumerate(zip(got, expected)):
    if a["sheet"] != b["sheet"]:
        fail("correctness", "row %d: sheet %r, expected %r" % (i, a["sheet"], b["sheet"]))
    if abs(a["coverage"] - b["coverage"]) > 1e-9:
        fail(
            "correctness",
            "row %d (%s): coverage %r, expected %r"
            % (i, a["sheet"], a["coverage"], b["coverage"]),
        )

try:
    empty = fn(build_job("T-EMPTY", []))
except Exception:
    traceback.print_exc()
    fail("correctness", "ink_coverage raised on an empty job")
if list(empty) != []:
    fail("correctness", "an empty job must report no rows, got %r" % (empty,))

# ---- efficiency gate ------------------------------------------------------

print("makeready builds during first ink_coverage(job): %d" % count)
print("threshold: %d (job has %d sheets on %d profiles)"
      % (THRESHOLD, SHEETS, len(job.profiles_used())))

if count <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)

print("FAIL(regressed)")
sys.exit(1)
