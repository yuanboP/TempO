"""Loft-floor decisions that read a booked lay."""

from ropewalk.lay import Lay


def fits_reel(lay, reel_fathoms):
    """Whether the lay's yarn-run sits on a reel of the given size."""
    if reel_fathoms < 0:
        raise ValueError("reel_fathoms must be non-negative")
    return lay.yarn_run() <= float(reel_fathoms)


def quote_hemp(lay, pence_per_fathom):
    """Hemp quote in pence for the booked run."""
    return lay.yarn_run() * float(pence_per_fathom)


def walk_passes(lay, walk_fathoms):
    """Trips down a walk of the given length to lay this rope."""
    if walk_fathoms <= 0:
        raise ValueError("walk_fathoms must be positive")
    run = lay.yarn_run()
    wf = float(walk_fathoms)
    passes = int(run // wf)
    if run > passes * wf:
        passes += 1
    return max(passes, 0)


def cut_list(lay, waste_rate=0.0):
    """Bolt lengths the heckler issues against the booked run."""
    if waste_rate < 0:
        raise ValueError("waste_rate must be non-negative")
    booked = lay.yarn_run()
    return {
        "mark": lay.label(),
        "booked": booked,
        "issued": booked * (1.0 + float(waste_rate)),
        "yarns": lay.yarn_count,
    }


def reel_plan(lays, reel_fathoms):
    """Pack booked lays onto reels, opening a new reel when the next will not sit."""
    reels = []
    current = []
    used = 0.0
    cap = float(reel_fathoms)
    for lay in lays:
        if not isinstance(lay, Lay):
            raise TypeError("reel_plan expects Lay instances")
        run = lay.yarn_run()
        if current and used + run > cap:
            reels.append(list(current))
            current = []
            used = 0.0
        current.append(lay)
        used += run
    if current:
        reels.append(current)
    return reels
