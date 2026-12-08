"""Drafts and the shed plans compiled from them.

A draft is the weaver's notation for a cloth: which shaft every warp end is
threaded through, which shafts each treadle lifts, and the order the treadles
are pressed in.  Compiling a draft walks every treadling step across every warp
end and records the shed -- which ends stand up when that treadle is pressed.
"""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class ShedPlan:
    """The compiled sheds of a draft, one row per treadling step."""

    draft_id: str
    raised: Tuple[Tuple[bool, ...], ...]
    lift_counts: Tuple[int, ...]
    floats: Tuple[int, ...]

    def step_count(self):
        return len(self.raised)

    def shed(self, step):
        return self.raised[step]


@dataclass(frozen=True)
class Draft:
    """A threading, a tie-up and a treadling order."""

    draft_id: str
    name: str
    shafts: int
    threading: Tuple[int, ...]
    tieup: Tuple[frozenset, ...]
    treadling: Tuple[int, ...]

    def shed_plan(self):
        return compile_shed_plan(self)

    def end_count(self):
        return len(self.threading)


def compile_shed_plan(draft):
    """Walk the draft and record the shed for every treadling step."""
    rows = []
    lifts = []
    floats = []
    threading = draft.threading
    for treadle in draft.treadling:
        lifted = draft.tieup[treadle]
        row = []
        count = 0
        longest = 0
        current = 0
        for shaft in threading:
            up = shaft in lifted
            row.append(up)
            if up:
                count += 1
                current += 1
                if current > longest:
                    longest = current
            else:
                current = 0
        rows.append(tuple(row))
        lifts.append(count)
        floats.append(longest)
    return ShedPlan(draft.draft_id, tuple(rows), tuple(lifts), tuple(floats))


def float_grade(longest_float):
    """Grade the longest weft float a draft produces."""
    if longest_float <= 3:
        return "firm"
    if longest_float <= 7:
        return "supple"
    if longest_float <= 15:
        return "slack"
    return "unstable"
