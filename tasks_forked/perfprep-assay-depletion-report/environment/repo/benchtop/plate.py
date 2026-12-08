"""Plate and well geometry."""

ROW_LETTERS = "ABCDEFGH"


class Well(object):
    __slots__ = ("well_id", "row", "col", "reagent", "nominal_uL")

    def __init__(self, well_id, row, col, reagent, nominal_uL):
        self.well_id = well_id
        self.row = int(row)
        self.col = int(col)
        self.reagent = reagent
        self.nominal_uL = float(nominal_uL)

    def __repr__(self):
        return "Well(%r, row=%d, col=%d, reagent=%r)" % (
            self.well_id, self.row, self.col, self.reagent)


class Plate(object):
    def __init__(self, name, wells):
        self.name = name
        self._wells = list(wells)
        self._by_id = {}
        for well in self._wells:
            if well.well_id in self._by_id:
                raise ValueError("duplicate well id %r" % well.well_id)
            self._by_id[well.well_id] = well

    @property
    def wells(self):
        return tuple(self._wells)

    def __len__(self):
        return len(self._wells)

    def well(self, well_id):
        try:
            return self._by_id[well_id]
        except KeyError:
            raise KeyError("plate %r has no well %r" % (self.name, well_id))

    def rows(self):
        seen = []
        for well in self._wells:
            if well.row not in seen:
                seen.append(well.row)
        return tuple(seen)

    def wells_in_row(self, row):
        return tuple(w for w in self._wells if w.row == row)

    @classmethod
    def grid(cls, name, rows, cols, reagent, nominal_uL):
        wells = []
        for row in range(rows):
            for col in range(cols):
                well_id = "%s%d" % (ROW_LETTERS[row], col + 1)
                wells.append(Well(well_id, row, col, reagent, nominal_uL))
        return cls(name, wells)
