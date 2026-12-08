from ropewalk import jack, strands
from ropewalk.table import LayTable


class Walk:
    """A ropewalk that lays coils from a mill's lay table."""

    def __init__(self, table):
        if not isinstance(table, LayTable):
            raise TypeError("table must be a LayTable")
        self.table = table

    def form_hawser(self, yarns, length_m):
        card = jack.press_card(self.table)
        specs = [strands.read_lay(y, card) for y in yarns]
        return strands.form_coil(yarns, specs, length_m, purpose="hawser")

    def form_sheet(self, yarns, length_m):
        card = jack.press_card(self.table)
        specs = [strands.read_lay(y, card) for y in yarns]
        return strands.form_coil(yarns, specs, length_m, purpose="sheet")

    def form_halyard(self, yarns, length_m):
        card = jack.press_card(self.table)
        specs = [strands.read_lay(y, card) for y in yarns]
        return strands.form_coil(yarns, specs, length_m, purpose="halyard")

    def form_warp(self, yarns, length_m):
        card = jack.press_card(self.table)
        specs = [strands.read_lay(y, card) for y in yarns]
        return strands.form_coil(yarns, specs, length_m, purpose="warp")

    def preview_pitch(self, yarns):
        card = jack.press_card(self.table)
        return [strands.read_lay(y, card).pitch_mm for y in yarns]

    def list_waxes(self, yarns):
        card = jack.press_card(self.table)
        return [strands.read_lay(y, card).wax for y in yarns]

    def count_strands(self, yarns):
        card = jack.press_card(self.table)
        specs = [strands.read_lay(y, card) for y in yarns]
        return [spec.strand_count for spec in specs]
