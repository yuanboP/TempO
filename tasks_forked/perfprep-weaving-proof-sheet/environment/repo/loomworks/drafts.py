"""The draft itself: threading, tie-up, treadling.

Nothing in this module looks at cloth.  It only holds what the weaver wrote
on point paper and says whether it is loom-worthy.
"""

from dataclasses import dataclass


class DraftError(ValueError):
    """Raised when a draft cannot be dressed onto a loom."""


@dataclass(frozen=True)
class Draft:
    """A shaft-loom draft.

    ``threading`` gives the shaft index for each warp end, left to right.
    ``tieup`` gives, for each treadle, the shafts that treadle raises.
    ``treadling`` gives the treadle index for each pick, first pick first.
    """

    name: str
    shafts: int
    threading: tuple
    tieup: tuple
    treadling: tuple

    def ends(self):
        """Number of warp ends in one threading repeat."""
        return len(self.threading)

    def picks(self):
        """Number of picks in one treadling repeat."""
        return len(self.treadling)

    def treadles(self):
        """Number of treadles the tie-up uses."""
        return len(self.tieup)


def check_draft(draft):
    """Raise :class:`DraftError` if the draft cannot be woven as written."""
    if draft.shafts < 2:
        raise DraftError("a draft needs at least two shafts")
    if not draft.threading:
        raise DraftError("empty threading")
    if not draft.treadling:
        raise DraftError("empty treadling")
    if not draft.tieup:
        raise DraftError("empty tie-up")
    for end, shaft in enumerate(draft.threading):
        if not 0 <= shaft < draft.shafts:
            raise DraftError("end %d is threaded on shaft %d" % (end, shaft))
    for treadle, risers in enumerate(draft.tieup):
        if not risers:
            raise DraftError("treadle %d raises nothing" % treadle)
        for shaft in risers:
            if not 0 <= shaft < draft.shafts:
                raise DraftError(
                    "treadle %d ties to shaft %d" % (treadle, shaft)
                )
    for pick, treadle in enumerate(draft.treadling):
        if not 0 <= treadle < len(draft.tieup):
            raise DraftError("pick %d presses treadle %d" % (pick, treadle))
    return draft


def straight_twill(shafts=8, ends=240, picks=32, rise=2, name=None):
    """A straight-draw twill, the draft every sampler starts from."""
    threading = tuple(end % shafts for end in range(ends))
    tieup = tuple(
        tuple((treadle + step) % shafts for step in range(rise))
        for treadle in range(shafts)
    )
    treadling = tuple(pick % shafts for pick in range(picks))
    label = name or "%d-shaft straight twill" % shafts
    return check_draft(Draft(label, shafts, threading, tieup, treadling))


def rosepath(shafts=4, repeats=30, picks=32, name=None):
    """A point-draw threading that turns back at each end of the run."""
    run = list(range(shafts)) + list(range(shafts - 2, 0, -1))
    threading = tuple((run * repeats)[: len(run) * repeats])
    tieup = tuple(
        ((treadle % shafts), (treadle + 1) % shafts) for treadle in range(shafts)
    )
    treadling = tuple((run * picks)[:picks])
    label = name or "%d-shaft rosepath" % shafts
    return check_draft(Draft(label, shafts, threading, tieup, treadling))
