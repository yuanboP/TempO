from __future__ import annotations

from typing import List, Tuple

from belfry.tower import Tower


def mute_report(tower: Tower) -> List[str]:
    return [bell.mark for bell in tower.card.all() if bell.clapper != "free"]


def cracked_list(tower: Tower) -> List[str]:
    return [bell.mark for bell in tower.card.all() if bell.cracked]


def rope_order(tower: Tower, ring: str) -> List[str]:
    bells = tower.card.in_ring(ring)
    return [bell.mark for bell in sorted(bells, key=lambda b: (b.note, b.mark))]


def circle_pairs(tower: Tower, ring: str) -> List[Tuple[str, str]]:
    marks = rope_order(tower, ring)
    if not marks:
        return []
    pairs = []
    for i, mark in enumerate(marks):
        pairs.append((mark, marks[(i + 1) % len(marks)]))
    return pairs
