"""Bind a suit to a lofting: lofted cuts plus the cloth bill."""

import math
from dataclasses import dataclass

from clewloft.geom import measure_panel


@dataclass(frozen=True)
class Cut:
    """Lofted outline of one panel. Edges already include allowances and camber."""

    name: str
    luff_mm: int
    leech_mm: int
    foot_mm: int


class Lofting:
    """The bound form of a suit: one cut per panel and the summed bill."""

    def __init__(self, stamp, cloth, cuts, metres, weight_g):
        self.stamp = stamp
        self.cloth = cloth
        self._cuts = list(cuts)
        self.metres = metres
        self.weight_g = weight_g

    @property
    def panel_count(self):
        return len(self._cuts)

    def cut(self, index):
        return self._cuts[index]

    def cuts(self):
        return tuple(self._cuts)


def loft(suit):
    found = getattr(suit, "_lofting", None)
    if found is not None and found.stamp == suit.stamp():
        return found
    bound = _bind(suit)
    suit._lofting = bound
    return bound


def loft_panel(suit, index):
    return loft(suit.narrow(index))


def ticket_from_lofting(lofting):
    """Cutting ticket for a lofting that holds exactly one panel."""
    if lofting.panel_count != 1:
        raise ValueError("ticket_from_lofting expects a lofting of one panel")
    cut = lofting.cut(0)
    return {
        "name": cut.name,
        "luff_mm": cut.luff_mm,
        "leech_mm": cut.leech_mm,
        "foot_mm": cut.foot_mm,
        "cloth_run_mm": round_half_up_metres(lofting.metres),
        "weight_g": lofting.weight_g,
        "cloth": lofting.cloth.id,
    }


def round_half_up_metres(metres):
    return int(math.floor(metres * 1000.0 + 0.5))


def _bind(suit):
    cuts = []
    run_mm = 0
    weight_g = 0
    for panel in suit.panels():
        measured = measure_panel(panel, suit.cloth, suit.seam_mm, suit.tabling_mm)
        cuts.append(
            Cut(
                name=measured.name,
                luff_mm=measured.luff_mm,
                leech_mm=measured.leech_mm,
                foot_mm=measured.foot_mm,
            )
        )
        run_mm += measured.run_mm
        weight_g += measured.weight_g
    return Lofting(
        stamp=suit.stamp(),
        cloth=suit.cloth,
        cuts=cuts,
        metres=run_mm / 1000.0,
        weight_g=weight_g,
    )
