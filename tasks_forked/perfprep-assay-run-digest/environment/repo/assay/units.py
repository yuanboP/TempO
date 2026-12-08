"""Concentration unit handling."""

UNIT_FACTORS = {
    "g/L": 1000.0,
    "mg/L": 1.0,
    "ug/L": 0.001,
}


class UnknownUnit(ValueError):
    pass


def convert(value, source, target):
    """Convert a concentration between two supported units."""
    try:
        factor = UNIT_FACTORS[source] / UNIT_FACTORS[target]
    except KeyError as exc:
        raise UnknownUnit(str(exc)) from exc
    return value * factor
