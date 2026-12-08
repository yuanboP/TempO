"""Beam checks against a chamber's gate opening."""

from typing import List

from lockside.cottage import Cottage
from lockside.models import Chamber, Craft


def craft_exceeding_beam(chamber: Chamber, cottage: Cottage) -> List[Craft]:
    """Craft in the upstream pound whose beam will not pass the gates."""
    flagged = []
    for craft in cottage.held():
        if craft.pound_id != chamber.upstream_id:
            continue
        if craft.chamber_id is not None:
            continue
        if craft.beam_m > chamber.max_beam_m:
            flagged.append(craft)
    flagged.sort(key=lambda c: (c.hailed_at, c.id))
    return flagged
