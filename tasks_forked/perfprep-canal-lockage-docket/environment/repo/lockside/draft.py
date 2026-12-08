"""Draft checks against a chamber's advertised maximum."""

from typing import List

from lockside.cottage import Cottage
from lockside.models import Chamber, Craft


def craft_exceeding_draft(chamber: Chamber, cottage: Cottage) -> List[Craft]:
    """Craft in the upstream pound whose draft will not pass the chamber."""
    flagged = []
    for craft in cottage.held():
        if craft.pound_id != chamber.upstream_id:
            continue
        if craft.chamber_id is not None:
            continue
        if craft.draft_m > chamber.max_draft_m:
            flagged.append(craft)
    flagged.sort(key=lambda c: (c.hailed_at, c.id))
    return flagged
