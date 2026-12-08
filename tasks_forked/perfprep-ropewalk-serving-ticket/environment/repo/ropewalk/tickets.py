"""Bench tickets taken from a booked lay."""

from ropewalk.lay import Lay


def worming_ticket(lay):
    """Small-stuff the worming bench draws for the grooves of this lay."""
    if not isinstance(lay, Lay):
        raise TypeError("worming_ticket expects a Lay")
    run = lay.yarn_run()
    return {
        "mark": lay.label(),
        "kind": "worming",
        "fathoms": run * 0.04,
    }


def parcel_ticket(lay):
    """Canvas the parcelling bench wraps over the worming."""
    if not isinstance(lay, Lay):
        raise TypeError("parcel_ticket expects a Lay")
    run = lay.yarn_run()
    return {
        "mark": lay.label(),
        "kind": "parcel",
        "yards": run * 0.15,
    }


def heart_ticket(lay, heart_rate=0.08):
    """Heart yarn drawn for a shroud-laid piece."""
    if heart_rate < 0:
        raise ValueError("heart_rate must be non-negative")
    run = lay.yarn_run()
    return {
        "mark": lay.label(),
        "kind": "heart",
        "fathoms": run * float(heart_rate),
    }


def serving_ticket(lay):
    raise NotImplementedError("serving_ticket is not yet implemented")
