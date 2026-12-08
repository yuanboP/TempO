"""Shared fixtures for the crucible test suite."""

from crucible.heats import Heat, Ingot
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
