"""Printable cards for individual hives."""

from .bands import band_of


def hive_card(survey, hive, harvests):
    """A short card for one hive, used by the yard-walk printout."""
    frames = sum(r.frames for r in harvests if r.hive_id == hive.hive_id)
    return {
        "hive_id": hive.hive_id,
        "yard_id": hive.yard_id,
        "band": band_of(survey, hive),
        "frames": frames,
    }


def yard_walk(survey, hives, harvests):
    """Cards for a whole yard, in hive-id order."""
    return [
        hive_card(survey, h, harvests)
        for h in sorted(hives, key=lambda h: h.hive_id)
    ]
