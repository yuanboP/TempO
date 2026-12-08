"""Sill clearance against the water on the upstream pound."""

from typing import List

from lockside.cottage import Cottage
from lockside.models import Chamber, Craft, Pound


def craft_that_ground(
    chamber: Chamber, pound: Pound, cottage: Cottage
) -> List[Craft]:
    """Craft that would sit on the sill at the pound's present level."""
    clearance = pound.level_m - chamber.sill_m
    flagged = []
    for craft in cottage.held():
        if craft.pound_id != chamber.upstream_id:
            continue
        if craft.chamber_id is not None:
            continue
        if craft.draft_m > clearance:
            flagged.append(craft)
    flagged.sort(key=lambda c: (c.hailed_at, c.id))
    return flagged
