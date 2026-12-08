"""Grader for the pour-certificate feature.

Run with python3 from the repository root.
"""

import subprocess
import sys

sys.path.insert(0, ".")

THRESHOLD = 8

from crucible import assay
from crucible.documents import DocumentDesk
from crucible.foundry import Foundry
from crucible.heats import Heat, Ingot, UnknownHeat, UnknownIngot
from crucible.shipments import Shipment, ShipmentLine

ELEMENTS = ("Si", "Fe", "Cu", "Mn", "Mg")


def make_heat(heat_id, alloy, count, seed):
    ingots = []
    for index in range(count):
        spectrum = tuple(
            (element, ((seed + index * 7 + pos * 3) % 97) / 100.0)
            for pos, element in enumerate(ELEMENTS)
        )
        ingots.append(
            Ingot(
                code="%s-%03d" % (heat_id, index),
                mass_kg=100.0 + (index % 8) * 0.25,
                spectrum=spectrum,
            )
        )
    return Heat(heat_id=heat_id, alloy=alloy, ingots=tuple(ingots))


def sample_heats():
    return [
        make_heat("H1001", "AA6061", 25, 3),
        make_heat("H1002", "AA6063", 25, 11),
        make_heat("H1003", "AA5052", 25, 29),
        make_heat("H1004", "AA6061", 25, 41),
    ]


def sample_shipment(heats):
    lines = []
    for index in range(40):
        heat = heats[index % len(heats)]
        ingot = heat.ingots[index % len(heat.ingots)]
        lines.append(
            ShipmentLine(
                heat_id=heat.heat_id, ingot_code=ingot.code, mass_kg=ingot.mass_kg
            )
        )
    return Shipment(ref="SH-8842", consignee="Kettering Extrusions", lines=tuple(lines))


def expected_certificate(heats, shipment):
    by_id = {heat.heat_id: heat for heat in heats}
    out = [
        "POUR CERTIFICATE %s" % shipment.ref,
        "CONSIGNEE %s" % shipment.consignee,
    ]
    total = 0.0
    for entry in shipment.lines:
        heat = by_id[entry.heat_id]
        stamp = assay.compute_signature(heat)[:6]
        out.append("  %s-%s  %.3f kg" % (stamp, entry.ingot_code, entry.mass_kg))
        total += entry.mass_kg
    out.append("TOTAL %d INGOTS %.3f KG" % (len(shipment.lines), total))
    return out


def fail(kind, message):
    print("FAIL(%s): %s" % (kind, message))
    sys.exit(1)


def main():
    heats = sample_heats()
    shipment = sample_shipment(heats)

    # ---------------------------------------------------------------- gate --
    desk = DocumentDesk(Foundry(heats))
    if not hasattr(desk, "pour_certificate"):
        fail("correctness", "DocumentDesk.pour_certificate is missing")

    try:
        produced = desk.pour_certificate(shipment)
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "pour_certificate raised %r" % (exc,))

    if not isinstance(produced, list) or not all(isinstance(x, str) for x in produced):
        fail("correctness", "pour_certificate must return a list of str")

    wanted = expected_certificate(heats, shipment)
    if produced != wanted:
        for index, (got, want) in enumerate(zip(produced, wanted)):
            if got != want:
                fail(
                    "correctness",
                    "line %d: got %r want %r" % (index, got, want),
                )
        fail(
            "correctness",
            "expected %d lines, got %d" % (len(wanted), len(produced)),
        )

    bad_heat = Shipment(
        ref="SH-0001",
        consignee="Nowhere Ltd",
        lines=(ShipmentLine("H9999", "H9999-000", 1.0),),
    )
    try:
        desk.pour_certificate(bad_heat)
    except UnknownHeat:
        pass
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "unknown heat raised %r, wanted UnknownHeat" % (exc,))
    else:
        fail("correctness", "unknown heat did not raise UnknownHeat")

    bad_ingot = Shipment(
        ref="SH-0002",
        consignee="Nowhere Ltd",
        lines=(ShipmentLine("H1001", "H1001-999", 1.0),),
    )
    try:
        desk.pour_certificate(bad_ingot)
    except UnknownIngot:
        pass
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "unknown ingot raised %r, wanted UnknownIngot" % (exc,))
    else:
        fail("correctness", "unknown ingot did not raise UnknownIngot")

    suite = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-q"],
        capture_output=True,
        text=True,
    )
    if suite.returncode != 0:
        fail("correctness", "existing test suite fails:\n%s" % suite.stderr[-2000:])

    # ------------------------------------------------------------- measure --
    fresh_heats = sample_heats()
    fresh_shipment = sample_shipment(fresh_heats)
    fresh_desk = DocumentDesk(Foundry(fresh_heats))

    original = assay.compute_signature
    calls = []

    def counted(heat):
        calls.append(heat.heat_id)
        return original(heat)

    assay.compute_signature = counted
    try:
        fresh_desk.pour_certificate(fresh_shipment)
    finally:
        assay.compute_signature = original

    observed = len(calls)
    print("heat signature computations: %d (threshold %d)" % (observed, THRESHOLD))
    print("distinct heats in shipment: %d" % len(set(calls)))

    if observed <= THRESHOLD:
        print("PASS(efficient)")
        sys.exit(0)
    print("FAIL(regressed)")
    sys.exit(1)


main()
