"""Bottle records and the stock row format they are read from."""

from dataclasses import dataclass

FORMATS = {
    "split": 375,
    "bottle": 750,
    "magnum": 1500,
    "jeroboam": 3000,
}


@dataclass(frozen=True)
class Bottle:
    """One bottle, either racked in the cellar or written on a manifest."""

    producer: str
    cuvee: str
    vintage: int
    format_ml: int = 750
    bay: str = ""
    slot: int = 0

    @property
    def position(self):
        """Human readable rack position, or the empty string when unracked."""
        if not self.bay:
            return ""
        return "{}-{:02d}".format(self.bay, self.slot)


def parse_row(row):
    """Read one pipe separated stock row into a :class:`Bottle`.

    ``producer | cuvee | vintage | format`` with an optional ``| bay | slot``.
    """
    parts = [part.strip() for part in row.split("|")]
    if len(parts) < 4:
        raise ValueError("stock row needs at least four fields: " + row)
    producer, cuvee, vintage, fmt = parts[0], parts[1], parts[2], parts[3]
    if fmt.lower() in FORMATS:
        millilitres = FORMATS[fmt.lower()]
    else:
        millilitres = int(fmt)
    bay, slot = "", 0
    if len(parts) >= 6 and parts[4]:
        bay = parts[4]
        slot = int(parts[5])
    return Bottle(producer, cuvee, int(vintage), millilitres, bay, slot)


def format_name(millilitres):
    """Name of a bottle format, falling back to the raw volume."""
    for name, size in FORMATS.items():
        if size == millilitres:
            return name
    return "{}ml".format(millilitres)
