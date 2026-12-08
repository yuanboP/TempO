
"""Grader for survey-drift-report. Run with python3 from the repo root."""

import sys

THRESHOLD = 8
PARCELS = 600


def fail(kind, detail=""):
    if detail:
        sys.stdout.write(detail + "\n")
    sys.stdout.write("FAIL(%s)\n" % kind)
    sys.exit(1)


try:
    from cartogram import index as index_mod
    from cartogram import report as report_mod
    from cartogram.model import Parcel, Sheet
except Exception as exc:  # import-time breakage counts as a broken patch
    fail("correctness", "import failed: %r" % (exc,))

drift_report = getattr(report_mod, "drift_report", None)
if not callable(drift_report):
    fail("correctness", "cartogram.report.drift_report is missing")


def norm(rows):
    out = []
    for row in rows:
        if not isinstance(row, dict):
            raise AssertionError("row is not a dict: %r" % (row,))
        keys = set(row.keys())
        if keys != {"tag", "from_band", "to_band", "weight_delta"}:
            raise AssertionError("unexpected keys: %r" % (sorted(keys),))
        if not isinstance(row["weight_delta"], int) or isinstance(row["weight_delta"], bool):
            raise AssertionError("weight_delta is not an int: %r" % (row["weight_delta"],))
        out.append(
            (row["tag"], row["from_band"], row["to_band"], row["weight_delta"])
        )
    return out


# ---------------------------------------------------------------- functional gate
try:
    prev = Sheet.of(
        "r1",
        [
            Parcel("PL-1", "arable", 40),
            Parcel("PL-2", "timber", 12),
            Parcel("PL-3", "wetland", 7),
            Parcel("PL-5", "fallow", 3),
        ],
    )
    curr = Sheet.of(
        "r2",
        [
            Parcel("PL-2", "timber", 20),
            Parcel("PL-1", "fallow", 40),
            Parcel("PL-9", "pasture", 5),
            Parcel("PL-3", "wetland", 7),
        ],
    )
    got = norm(drift_report(prev, curr))
    want = [
        ("PL-2", "timber", "timber", 8),
        ("PL-1", "arable", "fallow", 0),
    ]
    assert got == want, "basic drift mismatch: %r != %r" % (got, want)

    # nothing drifted
    assert norm(drift_report(prev, prev)) == [], "self-comparison should be empty"

    # empty current sheet
    assert norm(drift_report(prev, Sheet.of("r3", []))) == [], "empty current sheet"

    # every current tag unknown to the previous revision
    only_new = Sheet.of("r4", [Parcel("PL-77", "timber", 1), Parcel("PL-78", "arable", 2)])
    assert norm(drift_report(prev, only_new)) == [], "unknown tags are not drift"

    # negative deltas
    lighter = Sheet.of("r5", [Parcel("PL-1", "arable", 11)])
    assert norm(drift_report(prev, lighter)) == [("PL-1", "arable", "arable", -29)]

    # a tag corrected later in the previous revision: the later entry is the
    # one the report compares against
    corrected = Sheet.of(
        "r6",
        prev.parcels + (Parcel("PL-2", "pasture", 100), Parcel("PL-1", "arable", 40)),
    )
    after = Sheet.of("r7", [Parcel("PL-2", "pasture", 90), Parcel("PL-1", "arable", 40)])
    assert norm(drift_report(corrected, after)) == [("PL-2", "pasture", "pasture", -10)], (
        "later entry in the previous revision must win: %r"
        % (norm(drift_report(corrected, after)),)
    )

    # order follows the current sheet
    wide_prev = Sheet.of("r8", [Parcel("T%d" % i, "arable", i) for i in range(6)])
    wide_curr = Sheet.of("r9", [Parcel("T%d" % i, "timber", i) for i in (5, 0, 3)])
    assert [r[0] for r in norm(drift_report(wide_prev, wide_curr))] == ["T5", "T0", "T3"]
except AssertionError as exc:
    fail("correctness", "assertion: %s" % (exc,))
except Exception as exc:
    fail("correctness", "raised: %r" % (exc,))


# ------------------------------------------------------------------ instrumentation
calls = {"n": 0}
real_build = index_mod.SheetIndex.build


def counting_build(sheet):
    calls["n"] += 1
    return real_build(sheet)


index_mod.SheetIndex.build = staticmethod(counting_build)

bands = ("arable", "pasture", "wetland", "timber", "fallow")
before_parcels = []
after_parcels = []
for i in range(PARCELS):
    tag = "PL-%05d" % i
    before_parcels.append(Parcel(tag, bands[i % 5], 10 + (i % 37)))
    after_parcels.append(Parcel(tag, bands[(i + 1) % 5], 10 + (i % 37) + (i % 3)))
big_prev = Sheet.of("rA", before_parcels)
big_curr = Sheet.of("rB", after_parcels)

try:
    rows = drift_report(big_prev, big_curr)
    observed = calls["n"]
    assert len(rows) == PARCELS, "workload should report every parcel, got %d" % len(rows)
except AssertionError as exc:
    index_mod.SheetIndex.build = real_build
    fail("correctness", "workload assertion: %s" % (exc,))
except Exception as exc:
    index_mod.SheetIndex.build = real_build
    fail("correctness", "workload raised: %r" % (exc,))
finally:
    index_mod.SheetIndex.build = real_build

sys.stdout.write("parcels=%d\n" % PARCELS)
sys.stdout.write("SheetIndex.build calls: %d (threshold <= %d)\n" % (observed, THRESHOLD))

if observed <= THRESHOLD:
    sys.stdout.write("PASS(efficient)\n")
    sys.exit(0)
sys.stdout.write("FAIL(regressed)\n")
sys.exit(1)
