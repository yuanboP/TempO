"""Thermal envelope for a kiln model.

The envelope is the ladder of temperatures paired with the steepest ramp the
element stack can hold at that temperature, plus the per-zone ceilings the
ladder was derived from.
"""

from dataclasses import dataclass

LADDER_FLOOR_C = 40
LADDER_TOP_C = 1320
LADDER_STEP_C = 5
DERATING_STEPS = 32
LADDER_HEAD_C_PER_HOUR = 330.0


@dataclass(frozen=True)
class Envelope:
    kiln_id: str
    zone_ceiling: tuple
    ladder: tuple
    drift_ppm: int


def _zone_ceiling(watts, chamber_litres, zone_index, zones):
    lift = 0.0
    for step in range(1, DERATING_STEPS + 1):
        share = watts / float(chamber_litres * step)
        lift += share / (1.0 + 0.017 * step * (zone_index + 1))
    return round(lift * 60.0 / zones, 4)


def compile_envelope(kiln):
    zones = kiln.element_zones
    ceilings = tuple(
        _zone_ceiling(kiln.element_watts[i], kiln.chamber_litres, i, zones)
        for i in range(zones)
    )
    raw = []
    temp = LADDER_FLOOR_C
    while temp <= LADDER_TOP_C:
        load = 0.0
        for i in range(zones):
            load += ceilings[i] / (1.0 + temp / 900.0) ** (1.0 + i * 0.25)
        raw.append((temp, load / zones))
        temp += LADDER_STEP_C
    head = max(value for _, value in raw)
    ladder = tuple(
        (temp, round(LADDER_HEAD_C_PER_HOUR * value / head, 1)) for temp, value in raw
    )
    drift = 0
    for _, ramp in ladder:
        drift += int(ramp) % 7
    return Envelope(kiln.kiln_id, ceilings, ladder, drift % 1000)


def ceiling_at(envelope, temp_c):
    held = envelope.ladder[0][1]
    for temp, ramp in envelope.ladder:
        if temp > temp_c:
            break
        held = ramp
    return held


def ladder_top(envelope):
    return envelope.ladder[-1][0]
