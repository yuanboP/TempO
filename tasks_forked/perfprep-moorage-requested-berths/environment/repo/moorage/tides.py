"""Tidal windows over the declared berth depths."""

from .index import normalise_code


def depths_at(quay, tide_m):
    """Depth alongside every berth at the given tide height."""
    index = quay.berth_index
    return {code: round(slot.berth.draft_m + tide_m, 3) for code, slot in index.items()}


def berths_open_to(quay, tide_m, draft_m):
    """Codes of the berths deep enough for ``draft_m`` at ``tide_m``."""
    index = quay.berth_index
    return tuple(
        code
        for code, slot in index.items()
        if slot.berth.draft_m + tide_m >= draft_m
    )


def first_tide_admitting(quay, code, draft_m, heights):
    """The first height in ``heights`` that floats ``draft_m`` at ``code``."""
    index = quay.berth_index
    slot = index[normalise_code(code)]
    for height in heights:
        if slot.berth.draft_m + height >= draft_m:
            return height
    return None
