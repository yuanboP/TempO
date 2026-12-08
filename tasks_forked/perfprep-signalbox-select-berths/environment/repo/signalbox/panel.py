
"""The signaller's panel."""

from .box import UnknownTrack


def aspect(box, code):
    """What one berth is showing."""
    return box.on(code).aspect


def aspects(box, codes):
    """What each of these berths is showing, skipping ones the box does not hold."""
    out = {}
    for code in codes:
        if box.holds(code) and code not in out:
            out[code] = box.on(code).aspect
    return out


def clear(box, codes):
    """Which of these berths are showing a proceed aspect, in the order given."""
    return [c for c in codes if box.holds(c) and box.on(c).aspect != "red"]
