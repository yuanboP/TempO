"""Well records and the small helpers that address them by code."""

from dataclasses import dataclass

ROW_LETTERS = "ABCDEFGHIJKLMNOP"


@dataclass(frozen=True)
class Well:
    """One addressable well of a plate."""

    code: str
    reagent: str
    row: str
    column: int
    control: bool = False

    @property
    def label(self):
        return "%s%02d" % (self.row, self.column)


def well_positions(layout):
    """Map every well code in ``layout`` to its ordinal position."""
    return {well.code: position for position, well in enumerate(layout.wells)}


def position_of(layout, code):
    """Ordinal position of the well addressed by ``code``."""
    return well_positions(layout)[code]


def reagent_of(layout, code):
    """Reagent loaded into the well addressed by ``code``."""
    return layout.wells[position_of(layout, code)].reagent


def parse_code(code):
    """Split a well code such as ``"C07"`` into ``("C", 7)``."""
    letter = code[0].upper()
    if letter not in ROW_LETTERS:
        raise ValueError("bad row letter in %r" % (code,))
    return letter, int(code[1:])
