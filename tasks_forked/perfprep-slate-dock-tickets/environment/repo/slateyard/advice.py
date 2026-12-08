from __future__ import annotations

from dataclasses import dataclass

from slateyard.models import Bargain
from slateyard.veins import vein_by_name


@dataclass(frozen=True)
class AgentAdvice:
    sett_id: str
    bargain_no: int
    vessel: str
    veins: tuple
    remarks: str
    stamp: str


def issue_agent_advice(bargain: Bargain) -> AgentAdvice:
    stamp = bargain.stamp
    names = []
    seen = set()
    remarks = []
    for slab in bargain.slabs:
        if slab.vein not in seen:
            seen.add(slab.vein)
            names.append(slab.vein)
            spec = vein_by_name(slab.vein)
            if spec is not None and slab.thickness_in > spec.max_thickness_in:
                remarks.append(f"{slab.tally_mark} over thick for {slab.vein}")
    return AgentAdvice(
        sett_id=bargain.sett_id,
        bargain_no=bargain.bargain_no,
        vessel=bargain.vessel,
        veins=tuple(names),
        remarks="; ".join(remarks),
        stamp=stamp,
    )
