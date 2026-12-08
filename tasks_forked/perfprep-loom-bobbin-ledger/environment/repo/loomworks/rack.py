"""The rack: how dressed warps are filed and found again."""

from typing import Dict, List

from .models import Warp
from .session import MillSession
from .shade import shade_family


def rack_slots(session: MillSession) -> Dict[str, List[str]]:
    """Warp names grouped by shade family."""
    slots: Dict[str, List[str]] = {}
    for warp in session.warps():
        family = shade_family(session.shade_key(warp))
        slots.setdefault(family, []).append(warp.name)
    return slots


def rack_card(session: MillSession, warp: Warp) -> str:
    """The card that hangs off the front of a racked warp."""
    key = session.shade_key(warp)
    return "%s | sett %d | ends %d | %s" % (warp.name, warp.sett, warp.width(), key[:10])


def matching_warps(session: MillSession, warp: Warp) -> List[str]:
    """Other warps on the floor sharing this warp's shade key."""
    key = session.shade_key(warp)
    return [
        other.name
        for other in session.warps()
        if other.name != warp.name and session.shade_key(other) == key
    ]
