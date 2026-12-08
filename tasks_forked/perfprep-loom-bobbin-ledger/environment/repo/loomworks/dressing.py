"""Dressing plans: what the floor hands to the weaver before a run."""

from typing import Dict, List

from .models import Warp
from .session import MillSession
from .shade import strand_tag


def dressing_plan(session: MillSession, warp: Warp) -> List[Dict[str, object]]:
    """One row per strand telling the weaver where each end is threaded."""
    key = session.shade_key(warp)
    plan = []
    for strand in warp.iter_strands():
        plan.append(
            {
                "slot": strand.slot,
                "fibre": strand.fibre,
                "dent": strand.slot // max(warp.sett, 1),
                "shade": key[:6],
            }
        )
    return plan


def reed_map(session: MillSession, warp: Warp) -> Dict[int, List[int]]:
    """Slots grouped by the dent of the reed they pass through."""
    session.shade_key(warp)
    dents: Dict[int, List[int]] = {}
    for strand in warp.iter_strands():
        dents.setdefault(strand.slot // max(warp.sett, 1), []).append(strand.slot)
    return dents


def anchor_note(warp: Warp) -> str:
    """The note pinned to the loom naming the strand it was squared against."""
    return strand_tag(warp, warp.anchor())


def dressing_summary(session: MillSession, warp: Warp) -> Dict[str, object]:
    """Headline figures for a dressed warp."""
    key = session.shade_key(warp)
    twists = [strand.twist for strand in warp.iter_strands()]
    return {
        "warp": warp.name,
        "shade": key,
        "ends": warp.width(),
        "mean_twist": round(sum(twists) / len(twists), 2) if twists else 0.0,
        "anchor": anchor_note(warp),
    }
