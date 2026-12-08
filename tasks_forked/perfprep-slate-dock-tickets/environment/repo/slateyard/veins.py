from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional


@dataclass(frozen=True)
class VeinSpec:
    name: str
    colour: str
    max_thickness_in: int
    royalty_pence: int


VEINS: Dict[str, VeinSpec] = {
    "Old Vein": VeinSpec("Old Vein", "blue-grey", 1, 3),
    "Red Vein": VeinSpec("Red Vein", "heather", 1, 4),
    "Striped Vein": VeinSpec("Striped Vein", "green-stripe", 2, 5),
    "Hard Blue": VeinSpec("Hard Blue", "dark blue", 1, 2),
    "Silver Grey": VeinSpec("Silver Grey", "pale", 1, 6),
}


def vein_by_name(name: str) -> Optional[VeinSpec]:
    return VEINS.get(name)


def royalty_pence_per_square(vein: str) -> int:
    spec = VEINS.get(vein)
    if spec is None:
        return 1
    return spec.royalty_pence
