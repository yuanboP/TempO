"""Grade a candidate implementation of crucible.report.stratum_column.

Run from the repository root: python3 oracle.py
"""

import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 3
WORKLOAD = 240


def fail(kind, detail):
    print("detail: %s" % detail)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


try:
    import crucible.stratify as stratify_mod
    import crucible.report as report_mod
    from crucible.fixtures import demo_batch, ragged_batch
    from crucible.models import Batch, Specimen
    from crucible.rules import StratumSpec
except Exception:
    fail("correctness", "package did not import:\n" + traceback.format_exc())

stratum_column = getattr(report_mod, "stratum_column", None)
if not callable(stratum_column):
    fail("correctness", "crucible.report.stratum_column is missing")


def expected(batch, spec):
    return tuple(spec.render(spec.key_for(item)) for item in batch)


def check(batch, spec, note):
    try:
        got = stratum_column(batch, spec)
    except Exception:
        fail("correctness", "%s raised:\n%s" % (note, traceback.format_exc()))
    if not isinstance(got, (tuple, list)):
        fail("correctness", "%s returned %r, not a sequence" % (note, type(got)))
    got = tuple(got)
    want = expected(batch, spec)
    if got != want:
        for position, (a, b) in enumerate(zip(got, want)):
            if a != b:
                fail(
                    "correctness",
                    "%s: position %d gave %r, expected %r" % (note, position, a, b),
                )
        fail(
            "correctness",
            "%s: length %d, expected %d" % (note, len(got), len(want)),
        )
    return got


# ---- functional gate -------------------------------------------------------

one_axis = StratumSpec(("family",))
two_axis = StratumSpec(("family", "band"))
four_axis = StratumSpec(("family", "band", "window", "furnace"))

check(Batch("D-EMPTY", []), two_axis, "empty docket")
check(Batch("D-ONE", [Specimen("A", "ni718", "f1", 33.0, 1)]), four_axis, "one specimen")
check(ragged_batch(), one_axis, "ragged docket, one axis")
check(ragged_batch(), four_axis, "ragged docket, four axes")
check(demo_batch(37), two_axis, "demo docket, two axes")
column = check(demo_batch(120), four_axis, "demo docket, four axes")

uniform = Batch(
    "D-UNIFORM",
    [Specimen("U%d" % i, "ti64", "f2", 200.0, 1) for i in range(9)],
)
flat = check(uniform, four_axis, "uniform docket")
if len(set(flat)) != 1:
    fail("correctness", "uniform docket produced %d distinct labels" % len(set(flat)))

# labels must agree with the rendering used by the existing reports
sample = demo_batch(60)
tally_labels = {name for name, _count in report_mod.stratum_tally(sample, two_axis)}
column_labels = set(check(sample, two_axis, "label agreement"))
if column_labels != tally_labels:
    fail(
        "correctness",
        "labels disagree with stratum_tally: %r"
        % sorted(column_labels.symmetric_difference(tally_labels)),
    )

# nothing already in the package may have shifted
if report_mod.thin_strata(ragged_batch(), one_axis, floor=2) != ("unclassified",):
    fail("correctness", "thin_strata behaviour changed")
if len(report_mod.heaviest_tags(sample, two_axis)) != len(tally_labels):
    fail("correctness", "heaviest_tags behaviour changed")

# ---- instrumented workload -------------------------------------------------

original = stratify_mod.factorise
counter = {"n": 0}


def counted(batch, spec):
    counter["n"] += 1
    return original(batch, spec)


stratify_mod.factorise = counted
try:
    workload = demo_batch(WORKLOAD, docket="D-WORKLOAD")
    result = stratum_column(workload, four_axis)
finally:
    stratify_mod.factorise = original

if tuple(result) != expected(workload, four_axis):
    fail("correctness", "workload column did not match on the instrumented run")

observed = counter["n"]
print("stratify.factorise calls on first use of a %d-specimen docket: %d"
      % (WORKLOAD, observed))
print("threshold: <= %d" % THRESHOLD)

if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
    raise SystemExit(1)
