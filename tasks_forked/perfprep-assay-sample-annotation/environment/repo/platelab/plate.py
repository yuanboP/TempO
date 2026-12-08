"""Plate layouts."""

from . import wells as _wells
from .wells import ROW_LETTERS, Well


class PlateLayout:
    """An ordered collection of wells addressed by code."""

    def __init__(self, name, wells):
        self.name = name
        self.wells = list(wells)
        self._positions = None

    def well_index(self):
        if self._positions is None:
            self._positions = _wells.well_positions(self)
        return self._positions

    def well(self, code):
        return self.wells[self.well_index()[code]]

    def has(self, code):
        return code in self.well_index()

    def codes(self):
        return [well.code for well in self.wells]

    def controls(self):
        return [well for well in self.wells if well.control]

    def rows(self):
        seen = []
        for well in self.wells:
            if well.row not in seen:
                seen.append(well.row)
        return seen

    def invalidate(self):
        self._positions = None

    def __len__(self):
        return len(self.wells)

    def __repr__(self):
        return "<PlateLayout %s wells=%d>" % (self.name, len(self.wells))


def build_layout(name, rows, columns, reagents=None, controls=()):
    """Build a rectangular plate layout, row-major."""
    reagents = reagents or {}
    controls = set(controls)
    made = []
    for r in range(rows):
        letter = ROW_LETTERS[r]
        for c in range(1, columns + 1):
            code = "%s%02d" % (letter, c)
            made.append(
                Well(
                    code=code,
                    reagent=reagents.get(code, "buffer"),
                    row=letter,
                    column=c,
                    control=code in controls,
                )
            )
    return PlateLayout(name, made)
