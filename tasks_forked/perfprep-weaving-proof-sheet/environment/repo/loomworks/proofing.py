"""Proofing aids -- what a weaver reads off the draft before dressing the loom.

These render single picks the way they appear on point paper, so a threading
error shows up as a broken diagonal before any yarn is cut.
"""

from .fabric import pick_face, pick_shed

WARP_MARK = "#"
WEFT_MARK = "."


def treadle_letter(treadle):
    """Treadles are lettered a, b, c ... on a printed draft."""
    return chr(ord("a") + treadle)


def pick_line(draft, pick):
    """The point-paper line for one pick, warp marks where the warp is up."""
    return "".join(
        WARP_MARK if up else WEFT_MARK for up in pick_face(draft, pick)
    )


def shed_note(draft, pick):
    """A human-readable note of the shafts raised on one pick."""
    lifted = sorted(pick_shed(draft, pick))
    return "shafts " + ", ".join(str(shaft + 1) for shaft in lifted)


def threading_line(draft):
    """The threading drawn as one character per end, shaft 1 as 'A'."""
    return "".join(chr(ord("A") + shaft) for shaft in draft.threading)


def treadling_column(draft):
    """The treadling drawn top to bottom, one letter per pick."""
    return "".join(treadle_letter(treadle) for treadle in draft.treadling)
