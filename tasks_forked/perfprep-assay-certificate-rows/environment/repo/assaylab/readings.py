"""Readings: one instrument result row, aligned to a layout."""

from dataclasses import dataclass

from .codes import canonical_code
from .layout import UnknownChannel


@dataclass(frozen=True)
class Reading:
    """Stored values for one sample, positioned by the batch layout."""

    sample_id: str
    values: tuple

    def value_at(self, position):
        return self.values[position]


def parse_batch(layout, records):
    """Build readings from loosely-keyed instrument records."""
    ordinals = layout.ordinals()
    width = len(layout)
    readings = []
    for record in records:
        values = [None] * width
        for key, raw in record.items():
            if key == "sample":
                continue
            position = ordinals.get(canonical_code(key))
            if position is None:
                raise UnknownChannel(key)
            values[position] = raw
        readings.append(Reading(record["sample"], tuple(values)))
    return readings


def restrict(layout, readings, codes):
    """Project readings onto a narrower layout built from ``codes``."""
    ordinals = layout.ordinals()
    keep = []
    for code in codes:
        position = ordinals.get(canonical_code(code))
        if position is None:
            raise UnknownChannel(code)
        keep.append(position)
    from .layout import Layout

    narrowed = Layout([layout.channels[p] for p in keep], layout.name)
    trimmed = [
        Reading(reading.sample_id, tuple(reading.values[p] for p in keep))
        for reading in readings
    ]
    return narrowed, trimmed
