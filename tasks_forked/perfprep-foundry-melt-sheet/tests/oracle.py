"""Grade a melt_sheet implementation."""

import sys

sys.path.insert(0, ".")

from crucible import PlanSession, load_order  # noqa: E402
from crucible import registry  # noqa: E402
from crucible.grades import UnknownGrade, render  # noqa: E402

THRESHOLD = 4

BIG = {
    "ref": "M-9107",
    "vendor": "northforge",
    "items": [{"code": c, "batches": n} for n, c in enumerate(
        ["NF-104", "NF-118", "NF-126", "NF-140", "NF-207", "NF-215",
         "NF-233", "NF-310", "NF-318", "NF-402", "NF-417", "NF-455",
         "NF-104", "NF-118", "NF-207", "NF-310", "NF-402", "NF-455",
         "NF-126", "NF-140", "NF-233", "NF-318", "NF-417", "NF-215"], start=1)],
}

SMALL = {
    "ref": "M-8801",
    "vendor": "northforge",
    "items": [{"code": "NF-118", "batches": 2},
              {"code": "NF-310", "batches": 4},
              {"code": "NF-118", "batches": 3}],
}


def fail(reason, note):
    print("note: %s" % note)
    print("FAIL(%s)" % reason)
    raise SystemExit(1)


def expected(payload):
    out = []
    for row in payload["items"]:
        line = registry.describe(payload["vendor"], row["code"])
        out.append("%s x%d" % (line, int(row["batches"])))
    return out


# ---- functional gate -------------------------------------------------------
if not hasattr(PlanSession, "melt_sheet"):
    fail("correctness", "PlanSession.melt_sheet is missing")

for payload in (SMALL, BIG):
    order = load_order(payload)
    try:
        got = PlanSession("Ellis Road").melt_sheet(order)
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "melt_sheet raised %r on %s" % (exc, payload["ref"]))
    if not isinstance(got, list) or not all(isinstance(x, str) for x in got):
        fail("correctness", "melt_sheet must return a list of str")
    want = expected(payload)
    if got != want:
        fail("correctness", "wrong sheet for %s: %r != %r" % (payload["ref"], got, want))

# a session that already holds the book must still be right
s = PlanSession("Ellis Road")
s.charge_plan(load_order(SMALL))
if s.melt_sheet(load_order(SMALL)) != expected(SMALL):
    fail("correctness", "wrong sheet from a warmed session")

# error behaviour survives
try:
    PlanSession("Ellis Road").melt_sheet(load_order(
        {"ref": "M-1", "vendor": "northforge", "items": [{"code": "NF-999", "batches": 1}]}))
except UnknownGrade:
    pass
except Exception as exc:  # noqa: BLE001
    fail("correctness", "unknown code raised %r, expected UnknownGrade" % (exc,))
else:
    fail("correctness", "unknown code did not raise UnknownGrade")

try:
    PlanSession("Ellis Road").melt_sheet(load_order(
        {"ref": "M-2", "vendor": "nowhere", "items": [{"code": "NF-104", "batches": 1}]}))
except registry.UnknownVendor:
    pass
except Exception as exc:  # noqa: BLE001
    fail("correctness", "unknown vendor raised %r, expected UnknownVendor" % (exc,))
else:
    fail("correctness", "unknown vendor did not raise UnknownVendor")

# other behaviour untouched
probe = PlanSession("Ellis Road")
small = load_order(SMALL)
if probe.pour_summary(small) != "M-8801: 9 batches, tap at 1218C":
    fail("correctness", "pour_summary changed")
if probe.bench_card(small) != [render(probe.grade_book("northforge").entry(c))
                               for c in ("NF-118", "NF-310")]:
    fail("correctness", "bench_card changed")

# ---- measurement -----------------------------------------------------------
real = registry.fetch_grade_book
count = {"n": 0}


def counting(vendor):
    count["n"] += 1
    return real(vendor)


registry.fetch_grade_book = counting
try:
    order = load_order(BIG)
    PlanSession("Ellis Road").melt_sheet(order)
finally:
    registry.fetch_grade_book = real

print("line items: %d" % len(order.items))
print("grade book assemblies: %d (threshold: <= %d)" % (count["n"], THRESHOLD))

if count["n"] <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
    raise SystemExit(1)
