"""Grade kiln-load-preview: correctness first, then the observed count."""

import sys
import traceback

THRESHOLD = 3
WORKLOAD_PIECES = 40


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


try:
    from kilnworks import fixtures, loads, planning, thermal
except Exception:
    traceback.print_exc()
    fail("correctness", "kilnworks did not import")

if not hasattr(loads, "preview_load"):
    fail("correctness", "kilnworks.loads.preview_load is missing")


def expected(kiln, ware_list):
    plans = [planning.plan_ware(kiln, w) for w in ware_list]
    rows = [(p.tag, p.peak_c, p.soak_minutes, p.risk) for p in plans]
    hottest = None
    best = None
    for tag, peak, _soak, _risk in rows:
        if best is None or peak > best:
            best = peak
            hottest = tag
    return {
        "kiln_id": kiln.kiln_id,
        "rows": rows,
        "total_soak_minutes": sum(r[2] for r in rows),
        "hottest_tag": hottest,
        "at_risk": tuple(r[0] for r in rows if r[3] != "ok"),
    }


def gate():
    cases = [
        (fixtures.SALT_KILN, fixtures.sample_wares(6)),
        (fixtures.TEST_KILN, fixtures.sample_wares(11)),
        (fixtures.BISQUE_ROOM, fixtures.sample_wares(17)),
        (fixtures.BISQUE_ROOM, ()),
        (fixtures.SALT_KILN, fixtures.sample_wares(1)),
    ]
    for kiln, ware_list in cases:
        label = "%s/%d" % (kiln.kiln_id, len(ware_list))
        try:
            got = loads.preview_load(kiln, ware_list)
        except Exception:
            traceback.print_exc()
            fail("correctness", "preview_load raised on %s" % label)
        want = expected(kiln, ware_list)

        if getattr(got, "kiln_id", None) != want["kiln_id"]:
            fail("correctness", "%s: kiln_id was %r" % (label, getattr(got, "kiln_id", None)))

        entries = getattr(got, "entries", None)
        if entries is None:
            fail("correctness", "%s: no entries attribute" % label)
        entries = list(entries)
        if len(entries) != len(want["rows"]):
            fail("correctness", "%s: %d entries, expected %d" % (label, len(entries), len(want["rows"])))
        for got_entry, row in zip(entries, want["rows"]):
            actual = (
                getattr(got_entry, "tag", None),
                getattr(got_entry, "peak_c", None),
                getattr(got_entry, "soak_minutes", None),
                getattr(got_entry, "risk", None),
            )
            if actual != row:
                fail("correctness", "%s: entry %r, expected %r" % (label, actual, row))

        if getattr(got, "total_soak_minutes", None) != want["total_soak_minutes"]:
            fail(
                "correctness",
                "%s: total_soak_minutes was %r, expected %r"
                % (label, getattr(got, "total_soak_minutes", None), want["total_soak_minutes"]),
            )
        if getattr(got, "hottest_tag", "?") != want["hottest_tag"]:
            fail(
                "correctness",
                "%s: hottest_tag was %r, expected %r"
                % (label, getattr(got, "hottest_tag", "?"), want["hottest_tag"]),
            )
        if tuple(getattr(got, "at_risk", ())) != want["at_risk"]:
            fail(
                "correctness",
                "%s: at_risk was %r, expected %r"
                % (label, tuple(getattr(got, "at_risk", ())), want["at_risk"]),
            )


gate()

real_build = thermal.build_kiln_model
observed = []


def counted(kiln):
    observed.append(kiln.kiln_id)
    return real_build(kiln)


thermal.build_kiln_model = counted
try:
    loads.preview_load(fixtures.BISQUE_ROOM, fixtures.sample_wares(WORKLOAD_PIECES))
except Exception:
    thermal.build_kiln_model = real_build
    traceback.print_exc()
    fail("correctness", "preview_load raised on the %d-piece load" % WORKLOAD_PIECES)
finally:
    thermal.build_kiln_model = real_build

count = len(observed)
print("pieces in the load: %d" % WORKLOAD_PIECES)
print("build_kiln_model calls: %d" % count)
print("threshold: %d" % THRESHOLD)
if count <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
