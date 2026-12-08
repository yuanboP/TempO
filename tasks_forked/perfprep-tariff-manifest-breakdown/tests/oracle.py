"""Grader for the manifest-breakdown feature. Run with python3 from the repo root."""

import os
import sys
import traceback

sys.path.insert(0, os.getcwd())

THRESHOLD = 4
FLEET = 40


def verdict(tag, detail=""):
    if detail:
        print(detail)
    print(tag)
    raise SystemExit(0)


try:
    from tariffkit.cards import Band, RateCard, apply_accessorials
    from tariffkit.shipments import Shipment
    from tariffkit import audit, cards, compiler, manifest, quoting
    from tariffkit.compiler import compile_card, price_line
    from tariffkit.quoting import quote_shipments
except Exception:
    verdict("FAIL(correctness)", "package did not import:\n" + traceback.format_exc())

if not hasattr(manifest, "explain_manifest"):
    verdict("FAIL(correctness)", "tariffkit.manifest.explain_manifest is missing")

ZONE_UPLIFT = {"A": 0, "B": 120, "C": 250, "D": 410, "E": 600, "F": 875}
BANDS = (Band(25, 310), Band(100, 240), Band(300, 195), Band(900, 160))
CODE_POOL = [(), ("LFT",), ("RES",), ("HAZ", "APT"), ("IND",), ("OVR", "LFT")]
ZONE_POOL = ["A", "B", "C", "D", "E", "F"]


def build_card(standing=()):
    return RateCard("INL-4407", BANDS, dict(ZONE_UPLIFT), tuple(standing))


def build_fleet(count):
    fleet = []
    for i in range(count):
        fleet.append(
            Shipment(
                "MV-%04d" % (i + 1),
                ZONE_POOL[i % len(ZONE_POOL)],
                7 + (i * 37) % 940,
                CODE_POOL[i % len(CODE_POOL)],
            )
        )
    return fleet


def field(row, name):
    if hasattr(row, name):
        return getattr(row, name)
    try:
        return row[name]
    except Exception:
        verdict("FAIL(correctness)", "manifest line is missing %r: %r" % (name, row))


def expected_rows(card, shipments):
    rows = []
    for shipment in shipments:
        tariff = compile_card(apply_accessorials(card, shipment.codes))
        base, surcharge = price_line(tariff, shipment.zone, shipment.billable_kg)
        rows.append(
            {
                "reference": shipment.reference,
                "zone": shipment.zone,
                "billable_kg": int(shipment.billable_kg),
                "base_cents": base,
                "surcharge_cents": surcharge,
                "total_cents": base + surcharge,
            }
        )
    return rows


# ---------------------------------------------------------------- correctness
for standing in ((), ("RES",)):
    card = build_card(standing)
    fleet = build_fleet(17)
    try:
        got = list(manifest.explain_manifest(card, fleet))
    except Exception:
        verdict("FAIL(correctness)", "explain_manifest raised:\n" + traceback.format_exc())
    want = expected_rows(card, fleet)
    if len(got) != len(want):
        verdict(
            "FAIL(correctness)",
            "expected %d manifest lines, got %d" % (len(want), len(got)),
        )
    for row, spec in zip(got, want):
        for name, value in spec.items():
            actual = field(row, name)
            if actual != value:
                verdict(
                    "FAIL(correctness)",
                    "%s: %s was %r, expected %r" % (spec["reference"], name, actual, value),
                )

card = build_card()
fleet = build_fleet(9)
if [q.total_cents for q in quote_shipments(card, fleet)] != [
    r["total_cents"] for r in expected_rows(card, fleet)
]:
    verdict("FAIL(correctness)", "quoting no longer agrees with the ladder")

if manifest.summarise_card(build_card(), ("HAZ",)).standing_codes != ("HAZ",):
    verdict("FAIL(correctness)", "summarise_card regressed")

# ------------------------------------------------------------------- counting
calls = [0]
watched = [compiler, cards, quoting, audit, manifest]


def counted(inner):
    def wrapper(*a, **k):
        calls[0] += 1
        return inner(*a, **k)

    return wrapper


originals = []
for module in watched:
    target = getattr(module, "compile_card", None)
    if target is not None:
        originals.append((module, target))
        setattr(module, "compile_card", counted(target))

cold_card = build_card()
cold_fleet = build_fleet(FLEET)
try:
    manifest.explain_manifest(cold_card, cold_fleet)
finally:
    for module, target in originals:
        setattr(module, "compile_card", target)

print("shipments on the manifest: %d" % FLEET)
print("observed compile_card calls: %d" % calls[0])
print("threshold: %d" % THRESHOLD)

if calls[0] <= THRESHOLD:
    verdict("PASS(efficient)")
verdict("FAIL(regressed)")
