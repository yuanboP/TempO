"""Sample records and the readings taken from them."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    """A tube on the tray."""

    code: str
    family: str
    signal: float
    dilution: float = 1.0


@dataclass(frozen=True)
class Reading:
    """A value taken off a calibrated channel."""

    code: str
    family: str
    value: float


def parse_sample(row):
    """Parse one ``code,family,signal[,dilution]`` line from a tray manifest."""
    parts = [part.strip() for part in row.split(",")]
    if len(parts) == 3:
        parts.append("1.0")
    if len(parts) != 4:
        raise ValueError("malformed tray row: %r" % (row,))
    return Sample(parts[0], parts[1], float(parts[2]), float(parts[3]))
