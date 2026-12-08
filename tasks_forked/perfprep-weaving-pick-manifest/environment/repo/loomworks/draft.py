"""Weaving drafts: threading, tie-up and treadling."""

from dataclasses import dataclass


class DraftError(ValueError):
    """Raised when a draft cannot be woven as written."""


@dataclass(frozen=True)
class Draft:
    """A complete weaving draft.

    ``threading`` gives the shaft each warp end is heddled on, ``tieup`` gives
    the shafts each treadle lifts, and ``treadling`` gives the treadle pressed
    for each pick in weaving order.
    """

    name: str
    threading: tuple
    treadling: tuple
    tieup: tuple
    warp_colors: tuple = ("indigo", "raw")
    weft_colors: tuple = ("madder", "weld", "woad")

    @property
    def end_count(self):
        return len(self.threading)

    @property
    def pick_count(self):
        return len(self.treadling)

    @property
    def shaft_count(self):
        return (max(self.threading) + 1) if self.threading else 0

    @property
    def treadle_count(self):
        return len(self.tieup)

    def warp_color(self, end):
        return self.warp_colors[end % len(self.warp_colors)]

    def weft_color(self, pick):
        return self.weft_colors[pick % len(self.weft_colors)]


def twill_draft(name, shafts=4, ends=32, picks=32,
                warp_colors=("indigo", "raw"),
                weft_colors=("madder", "weld", "woad")):
    """A straight-draw twill on *shafts* shafts."""
    threading = tuple(end % shafts for end in range(ends))
    tieup = tuple(tuple(sorted({t % shafts, (t + 1) % shafts}))
                  for t in range(shafts))
    treadling = tuple(pick % shafts for pick in range(picks))
    return Draft(name, threading, treadling, tieup, warp_colors, weft_colors)


def sateen_draft(name, shafts=5, ends=40, picks=40, step=2,
                 warp_colors=("flax", "walnut"),
                 weft_colors=("cochineal", "logwood")):
    """A satin-face draft stepping *step* shafts per pick."""
    threading = tuple((end * step) % shafts for end in range(ends))
    tieup = tuple((t,) for t in range(shafts))
    treadling = tuple((pick * step) % shafts for pick in range(picks))
    return Draft(name, threading, treadling, tieup, warp_colors, weft_colors)
