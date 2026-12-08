"""Report shapes built from a layout and a batch of readings."""

from .codes import canonical_code
from .layout import UnknownChannel


def _reported(value, channel):
    """Stored value converted into the channel's reporting form."""
    if value is None:
        return "n/d"
    scaled = value * channel.factor
    if channel.decimals == 0:
        return int(round(scaled))
    return round(scaled, channel.decimals)


def tabulate(layout, readings, codes):
    """A row of reported values per reading, in the order of ``codes``."""
    ordinals = layout.ordinals()
    positions = []
    for code in codes:
        position = ordinals.get(canonical_code(code))
        if position is None:
            raise UnknownChannel(code)
        positions.append(position)
    rows = []
    for reading in readings:
        rows.append(
            tuple(
                _reported(reading.values[p], layout.channels[p])
                for p in positions
            )
        )
    return rows


def headers(layout, codes):
    ordinals = layout.ordinals()
    out = []
    for code in codes:
        position = ordinals.get(canonical_code(code))
        if position is None:
            raise UnknownChannel(code)
        out.append(layout.channels[position].label())
    return out


def flag_exceedances(layout, readings, limits):
    """Sample ids whose stored values breach any ceiling in ``limits``."""
    ordinals = layout.ordinals()
    checks = []
    for code, ceiling in limits.items():
        position = ordinals.get(canonical_code(code))
        if position is None:
            raise UnknownChannel(code)
        checks.append((code, position, ceiling))
    flagged = []
    for reading in readings:
        hits = []
        for code, position, ceiling in checks:
            stored = reading.values[position]
            if stored is not None and stored > ceiling:
                hits.append(code)
        if hits:
            flagged.append((reading.sample_id, tuple(hits)))
    return flagged


def column_stats(layout, readings, code):
    """Count, minimum and maximum of one channel across the batch."""
    position = layout.ordinals().get(canonical_code(code))
    if position is None:
        raise UnknownChannel(code)
    seen = [r.values[position] for r in readings if r.values[position] is not None]
    if not seen:
        return {"count": 0, "min": None, "max": None}
    return {"count": len(seen), "min": min(seen), "max": max(seen)}
