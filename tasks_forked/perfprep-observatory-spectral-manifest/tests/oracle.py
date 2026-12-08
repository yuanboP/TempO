import sys
import traceback

sys.path.insert(0, ".")

from observatory import registry, report
from observatory.catalog import Catalog
from observatory.plans import build_plan

THRESHOLD = 3

ENTRIES = [
    ("f%02d" % i, "HD %d" % (10000 + i * 7), 30 + i, "V" if i % 2 else "R")
    for i in range(30)
]


def make_plan():
    return build_plan("2026-04-02", "Cerro Pardo", ENTRIES)


def verdict(tag):
    print(tag)
    raise SystemExit(0 if tag == "PASS(efficient)" else 1)


manifest = getattr(report, "spectral_manifest", None)
if manifest is None or not callable(manifest):
    print("observatory.report.spectral_manifest is missing")
    verdict("FAIL(correctness)")

# ---- functional gate -------------------------------------------------------
try:
    truth = registry.fetch_records([entry[1] for entry in ENTRIES])
    expected = [
        {
            "slot": slot,
            "label": label,
            "designation": designation,
            "spectral_class": truth[designation]["spectral_class"],
            "constellation": truth[designation]["constellation"],
            "seconds": seconds,
        }
        for slot, (label, designation, seconds, _filt) in enumerate(ENTRIES)
    ]
    observed = manifest(make_plan(), Catalog())
    if list(observed) != expected:
        print("manifest rows did not match the expected rows")
        verdict("FAIL(correctness)")

    dup_entries = [
        ("a", "HD 10035", 20, "V"),
        ("b", "HD 10035", 25, "R"),
        ("c", "HD 10042", 30, "V"),
    ]
    dup_plan = build_plan("2026-04-03", "Cerro Pardo", dup_entries)
    dup_rows = manifest(dup_plan, Catalog())
    if [row["label"] for row in dup_rows] != ["a", "b", "c"]:
        print("repeated designations were collapsed")
        verdict("FAIL(correctness)")
    if dup_rows[0]["spectral_class"] != dup_rows[1]["spectral_class"]:
        print("repeated designations disagreed")
        verdict("FAIL(correctness)")

    bad_plan = build_plan("2026-04-04", "Cerro Pardo", [("x", "HD 3", 20, "V")])
    try:
        manifest(bad_plan, Catalog())
    except registry.UnknownDesignation:
        pass
    else:
        print("unknown designation did not raise")
        verdict("FAIL(correctness)")

    listings = report.airmass_table(make_plan(), Catalog())
    if len(listings) != len(ENTRIES):
        print("existing listings stopped working")
        verdict("FAIL(correctness)")
except SystemExit:
    raise
except Exception:
    traceback.print_exc()
    verdict("FAIL(correctness)")

# ---- measurement -----------------------------------------------------------
calls = {"n": 0}
original = registry.fetch_records


def counting_fetch_records(designations):
    designations = list(designations)
    calls["n"] += 1
    return original(designations)


registry.fetch_records = counting_fetch_records
try:
    manifest(make_plan(), Catalog())
finally:
    registry.fetch_records = original

print("archive queries for a %d-exposure plan: %d (threshold: %d)" % (
    len(ENTRIES), calls["n"], THRESHOLD))

if calls["n"] <= THRESHOLD:
    verdict("PASS(efficient)")
verdict("FAIL(regressed)")
