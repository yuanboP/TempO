"""How a draft loads the shafts and treadles of a loom, and how close the
ends should be set in the reed.
"""

from .drafts import DraftError


def end_shaft(draft, end):
    """The shaft carrying the warp end at *end*."""
    if not 0 <= end < draft.ends:
        raise DraftError("no warp end %d" % end)
    return draft.threading[end]


def shaft_load(draft):
    """Warp ends carried by each shaft."""
    load = [0] * draft.shafts
    for shaft in draft.threading:
        load[shaft] += 1
    return load


def treadle_load(draft):
    """Picks worked by each treadle."""
    load = [0] * draft.treadles
    for treadle in draft.treadling:
        load[treadle] += 1
    return load


def heaviest_shaft(draft):
    """The shaft carrying the most warp ends, lowest numbered on a tie."""
    load = shaft_load(draft)
    return load.index(max(load))


def sett_estimate(draft, wraps_per_inch):
    """Ends per inch for a yarn measured at *wraps_per_inch*."""
    if wraps_per_inch <= 0:
        raise DraftError("wraps per inch must be positive")
    share = max(shaft_load(draft)) / draft.ends
    return round(wraps_per_inch * (0.5 + 0.25 * share), 2)


def reed_plan(draft, dents_per_inch, wraps_per_inch):
    """Ends per dent, and the width the warp will occupy."""
    sett = sett_estimate(draft, wraps_per_inch)
    if dents_per_inch <= 0:
        raise DraftError("dents per inch must be positive")
    per_dent = max(1, round(sett / dents_per_inch))
    dents = -(-draft.ends // per_dent)
    return {
        "sett": sett,
        "ends_per_dent": per_dent,
        "dents": dents,
        "width_inches": round(dents / dents_per_inch, 2),
    }
