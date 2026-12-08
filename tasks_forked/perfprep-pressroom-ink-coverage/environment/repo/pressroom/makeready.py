"""Makeready: a press profile compiled into the tables the floor works from."""

from .profiles import PressProfile


class Makeready:
    """The compiled form of a press profile.

    Holds the per-cell ink load table, the plate key the platemaker stamps on
    the run sheet, and a scratch list the callers use while they work.
    """

    def __init__(self, profile):
        if not isinstance(profile, PressProfile):
            raise TypeError("Makeready takes a PressProfile")
        self.profile = profile
        self.rows = profile.sheet_rows
        self.cols = profile.sheet_cols
        self.ink_limit = profile.ink_limit
        self.screen = profile.screen

        table = []
        for r in range(self.rows):
            band = []
            acc = (self.screen * (r + 3)) % 977
            for c in range(self.cols):
                acc = (acc * 31 + c * 17 + self.screen) % 977
                band.append(round(0.01 + (acc % 91) / 900.0, 6))
            table.append(band)
        self.cell_load = table

        self.plate_key = "%s/%d/%dx%d" % (
            profile.name,
            self.screen,
            self.rows,
            self.cols,
        )
        self.scratch = []

    def reset(self):
        """Clear the scratch list so the next caller starts clean."""
        self.scratch.clear()

    def coverage(self, cells):
        """Total ink load of ``cells``, clamped at the profile ink limit."""
        total = 0.0
        for r, c in cells:
            total += self.cell_load[r % self.rows][c % self.cols]
        if total > self.ink_limit:
            total = self.ink_limit
        return round(total, 4)

    def band_load(self, row):
        """Ink load of one band of the sheet."""
        band = self.cell_load[row % self.rows]
        return round(sum(band), 4)

    def margin(self, row, col):
        """Trim margin implied by the cell load at ``(row, col)``."""
        load = self.cell_load[row % self.rows][col % self.cols]
        return round(0.5 + load * 2.0, 4)

    def note(self, text):
        self.scratch.append(text)
        return len(self.scratch)

    def __repr__(self):
        return "<Makeready %s>" % self.plate_key


def forge(profile):
    """Compile a press profile into a makeready."""
    return Makeready(profile)
