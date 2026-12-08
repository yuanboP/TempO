"""Standing vats and the helper that stands a new one."""

from .cloth import DyedBolt, RibbonLot, Swatch
from .errors import IncompatibleLiquor
from .mordants import accepts
from . import shades


_issued = 0


def charge_firebox(liquor):
    global _issued
    _issued += 1
    return _issued


class Vat:
    def __init__(self, liquor):
        self.liquor = liquor
        self.firebox_id = charge_firebox(liquor)
        self.passes = 0

    def shade_for(self, fibre):
        return shades.of(self.liquor, fibre)

    def _take(self, fibre):
        if not accepts(self.liquor, fibre):
            raise IncompatibleLiquor(
                "%s will not take %s" % (fibre, self.liquor.label())
            )

    def dip(self, bolt, minutes):
        if minutes <= 0:
            raise ValueError("minutes must be positive")
        self._take(bolt.fibre)
        self.passes += 1
        return DyedBolt(
            fibre=bolt.fibre,
            yards=bolt.yards,
            shade=self.shade_for(bolt.fibre),
            liquor_key=self.liquor.key(),
            minutes=minutes,
        )

    def swatch(self, fibre):
        self._take(fibre)
        return Swatch(
            fibre=fibre,
            shade=self.shade_for(fibre),
            liquor_key=self.liquor.key(),
        )

    def tint(self, fibre, metres):
        if metres <= 0:
            raise ValueError("metres must be positive")
        self._take(fibre)
        self.passes += 1
        return RibbonLot(
            fibre=fibre,
            metres=metres,
            shade=self.shade_for(fibre),
            liquor_key=self.liquor.key(),
        )


def raise_vat(liquor):
    """Stand a vat charged with `liquor` and bind its firebox."""
    return Vat(liquor)
