"""Expansion of a draft into a per-pick lift plan."""

from .draft import DraftError

MAX_SHAFTS = 32


class LiftPlan:
    """The woven shape of a draft, pick by pick."""

    def __init__(self, draft, sheds, floats, checksum):
        self.draft = draft
        self._sheds = sheds
        self._floats = floats
        self.checksum = checksum

    @property
    def pick_count(self):
        return len(self._sheds)

    def shed_at(self, pick):
        """A tuple of booleans, one per warp end, True where the end is up."""
        return self._sheds[pick]

    def lift_at(self, pick):
        """The shafts raised for *pick*, ascending."""
        shed = self._sheds[pick]
        threading = self.draft.threading
        shafts = set()
        for end, up in enumerate(shed):
            if up:
                shafts.add(threading[end])
        return tuple(sorted(shafts))

    def warp_up_at(self, pick):
        """How many warp ends are raised for *pick*."""
        return sum(1 for up in self._sheds[pick] if up)

    def float_at(self, pick):
        """The longest run of like-facing ends in *pick*."""
        return self._floats[pick]

    def selvage_at(self, pick):
        """The side the shuttle enters from for *pick*."""
        return "left" if self._sheds[pick][0] else "right"


def _tieup_masks(draft):
    masks = []
    for treadle, shafts in enumerate(draft.tieup):
        if not shafts:
            raise DraftError("treadle %d lifts no shaft" % treadle)
        mask = 0
        for shaft in shafts:
            if shaft < 0 or shaft >= MAX_SHAFTS:
                raise DraftError("shaft %d out of range" % shaft)
            mask |= 1 << shaft
        masks.append(mask)
    return masks


def build_plan(draft):
    """Expand *draft* into a :class:`LiftPlan` covering every pick."""
    masks = _tieup_masks(draft)
    threading = draft.threading
    for end, shaft in enumerate(threading):
        if shaft < 0 or shaft >= MAX_SHAFTS:
            raise DraftError("end %d heddled on shaft %d" % (end, shaft))
    sheds = []
    floats = []
    checksum = 0
    for pick, treadle in enumerate(draft.treadling):
        if treadle < 0 or treadle >= len(masks):
            raise DraftError("pick %d presses undefined treadle %d" % (pick, treadle))
        mask = masks[treadle]
        row = tuple(bool(mask >> shaft & 1) for shaft in threading)
        sheds.append(row)
        run = 0
        best = 0
        prev = None
        for up in row:
            if up is prev:
                run += 1
            else:
                run = 1
                prev = up
            if run > best:
                best = run
        floats.append(best)
        raised = sum(end for end, up in enumerate(row) if up)
        checksum = (checksum * 131 + raised) % 1000003
    return LiftPlan(draft, tuple(sheds), tuple(floats), checksum)
