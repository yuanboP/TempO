"""Hail order of craft waiting above a chamber."""

from typing import List

from lockside.cottage import Cottage
from lockside.models import Chamber, Craft


def waiting_in_hail_order(chamber: Chamber, cottage: Cottage) -> List[Craft]:
    """Craft in the upstream pound, not already in a chamber, by hail time."""
    waiting = []
    for craft in cottage.held():
        if craft.pound_id != chamber.upstream_id:
            continue
        if craft.chamber_id is not None:
            continue
        waiting.append(craft)
    waiting.sort(key=lambda c: (c.hailed_at, c.id))
    return waiting
