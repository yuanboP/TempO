"""Casks on a bonded vault floor and the bond that holds them."""


class Cask:
    """One cask standing in a vault."""

    def __init__(
        self,
        mark,
        spirit,
        strength,
        litres,
        floor,
        stack,
        stave_brand,
        head_paint,
        bung_seal,
    ):
        self.mark = mark
        self.spirit = spirit
        self.strength = strength
        self.litres = litres
        self.floor = floor
        self.stack = stack
        self.stave_brand = stave_brand
        self.head_paint = head_paint
        self.bung_seal = bung_seal

    def location(self):
        return "F%s-%s" % (self.floor, self.stack)


class Bond:
    """A sealed group of casks for one vault quarter."""

    def __init__(self, vault_id, quarter, casks, dip, officer):
        self.vault_id = vault_id
        self.quarter = quarter
        self.casks = list(casks)
        self.dip = dip
        self.officer = officer

    def marks(self):
        return [cask.mark for cask in self.casks]
