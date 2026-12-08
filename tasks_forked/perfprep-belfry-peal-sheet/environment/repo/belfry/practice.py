from __future__ import annotations

from typing import List, Tuple

from belfry.tower import Tower


def sally_board(tower: Tower, ring: str) -> List[Tuple[str, str]]:
    bells = tower.card.in_ring(ring)
    ordered = sorted(bells, key=lambda b: (b.note, b.mark))
    return [(bell.mark, bell.rope) for bell in ordered]


def weight_total(tower: Tower, ring: str) -> int:
    return sum(bell.cwt for bell in tower.card.in_ring(ring))


def free_in_ring(tower: Tower, ring: str) -> List[str]:
    return [
        bell.mark
        for bell in tower.card.in_ring(ring)
        if bell.clapper == "free"
    ]


def practice_slate(tower: Tower) -> List[str]:
    bells = sorted(tower.card.all(), key=lambda b: (b.ring, b.note, b.mark))
    return [f"{bell.mark}:{bell.note}:{bell.clapper}" for bell in bells]
