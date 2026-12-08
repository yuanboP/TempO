"""Croze marks burned into a stave's chime."""

from dataclasses import dataclass

# Cooper's punch-wheel: each bite is a wheel stop, not a letter the mill wrote.
_WHEEL = {
    0: "o",
    1: "i",
    2: "u",
    3: "e",
    4: "a",
    5: "y",
    6: "w",
    7: "v",
    8: "r",
    9: "k",
}


@dataclass(frozen=True)
class Croze:
    """A burned croze: mill stamp plus the bite sequence on the wheel."""

    mill: str
    bites: tuple

    def __post_init__(self):
        if not self.mill or not self.mill.isidentifier():
            raise ValueError("mill must be a non-empty identifier")
        if not self.bites:
            raise ValueError("bites must not be empty")
        object.__setattr__(self, "bites", tuple(int(b) for b in self.bites))


def brand_legend(croze):
    """Return the brand string a slip clerk writes for this croze."""
    body = "".join(_WHEEL[b % 10] for b in croze.bites)
    return "%s/%s" % (croze.mill, body)


def croze_from_parts(mill, bites):
    return Croze(mill=mill, bites=tuple(bites))
