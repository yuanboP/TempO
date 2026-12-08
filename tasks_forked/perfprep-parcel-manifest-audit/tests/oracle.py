"""Grader for parcelyard-manifest-audit. Run with python3 from the repo root."""

import sys
import traceback

sys.path.insert(0, ".")

from parcelyard import pattern as pattern_module
from parcelyard.depot import Depot
from parcelyard.manifest import Parcel

ZONES = ["ALPHA", "BRAVO", "CEDAR", "DELTA", "ECHO", "FLINT", "GROVE", "HAVEN"]
CITIES = ["CHICAGO", "PEORIA", "OMAHA", "AURORA", "SALEM"]

THRESHOLD = 48


def rule_records():
    records = []
    for index, zone in enumerate(ZONES):
        records.append(("%s-express" % zone.lower(), "NA/US/%s/:city/EXPRESS" % zone, "BIN-%dA" % index, 50))
        records.append(("%s-lot" % zone.lower(), "NA/US/%s/:city/#lot" % zone, "BIN-%dB" % index, 20))
        records.append(("%s-any" % zone.lower(), "NA/US/%s/*" % zone, "BIN-%dC" % index, 0))
    return records


def parcels():
    out = []
    for i in range(40):
        zone = ZONES[i % len(ZONES)]
        city = CITIES[(i * 3) % len(CITIES)]
        kind = i % 5
        if kind == 0:
            address = "na/us/%s/%s/express" % (zone.lower(), city.lower())
        elif kind == 1:
            address = "na/us/%s/%s/%04d" % (zone.lower(), city.lower(), i * 7)
        elif kind == 2:
            address = "NA/US/%s/%s/WEST/DOCK" % (zone, city)
        elif kind == 3:
            address = " na//us/%s/%s/ " % (zone.lower(), city.lower())
        else:
            address = "na/ca/%s/%s/express" % (zone.lower(), city.lower())
        out.append(Parcel(barcode="PK%03d" % i, address=address, weight_g=100 + i))
    return out


def build_depot():
    depot = Depot("north")
    for rule_id, spec, bin_id, priority in rule_records():
        depot.register(rule_id, spec, bin_id, priority)
    return depot


def reference(depot, items):
    order = list(depot.rules())
    matchers = [(r.rule_id, r.bin_id, pattern_module.compile_pattern(r.spec)) for r in order]
    rows, unrouted, shadowed = [], [], {}
    for parcel in items:
        target = pattern_module.normalize_address(parcel.address)
        candidates, winner, fields = [], None, {}
        for rule_id, bin_id, matcher in matchers:
            hit = matcher.match(target)
            if hit is None:
                continue
            candidates.append(rule_id)
            if winner is None:
                winner = (rule_id, bin_id)
                fields = hit
            else:
                shadowed[rule_id] = shadowed.get(rule_id, 0) + 1
        if winner is None:
            unrouted.append(parcel.barcode)
        rows.append({
            "barcode": parcel.barcode,
            "rule_id": winner[0] if winner else None,
            "bin_id": winner[1] if winner else None,
            "fields": fields,
            "candidates": candidates,
        })
    return {"rows": rows, "unrouted": unrouted, "shadowed": shadowed}


def fail(kind, message):
    print("observed: n/a  threshold: %d" % THRESHOLD)
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    depot = build_depot()
    items = parcels()

    if not hasattr(depot, "audit_manifest"):
        fail("correctness", "Depot.audit_manifest is missing")

    expected = reference(depot, items)
    assert any(len(r["candidates"]) > 1 for r in expected["rows"])
    assert expected["unrouted"] and expected["shadowed"]

    try:
        got = depot.audit_manifest(items)
    except Exception:
        traceback.print_exc()
        fail("correctness", "audit_manifest raised")

    if not isinstance(got, dict):
        fail("correctness", "expected a dict, got %r" % type(got).__name__)
    for key in ("rows", "unrouted", "shadowed"):
        if key not in got:
            fail("correctness", "missing key %r in result" % key)
    if list(got["rows"]) != expected["rows"]:
        for a, b in zip(list(got["rows"]) + [None], expected["rows"] + [None]):
            if a != b:
                fail("correctness", "row mismatch:\n  got      %r\n  expected %r" % (a, b))
        fail("correctness", "rows differ in length")
    if list(got["unrouted"]) != expected["unrouted"]:
        fail("correctness", "unrouted mismatch:\n  got      %r\n  expected %r"
             % (list(got["unrouted"]), expected["unrouted"]))
    if dict(got["shadowed"]) != expected["shadowed"]:
        fail("correctness", "shadowed mismatch:\n  got      %r\n  expected %r"
             % (dict(got["shadowed"]), expected["shadowed"]))

    # single parcel behaviour must still line up
    solo = depot.audit_manifest([items[0]])
    if list(solo["rows"]) != [expected["rows"][0]]:
        fail("correctness", "single parcel audit disagrees with the full run")

    fresh = build_depot()
    original = pattern_module.compile_pattern
    counter = {"n": 0}

    def counted(spec):
        counter["n"] += 1
        return original(spec)

    pattern_module.compile_pattern = counted
    try:
        fresh.audit_manifest(items)
    finally:
        pattern_module.compile_pattern = original

    observed = counter["n"]
    print("observed: %d  threshold: %d" % (observed, THRESHOLD))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        sys.exit(0)
    print("FAIL(regressed)")
    sys.exit(1)


main()
