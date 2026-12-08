"""Weight checks run over a whole revision."""

from __future__ import annotations

from typing import Dict, Iterable, List

from .index import SheetIndex
from .model import Sheet, total_weight


def weight_audit(sheet: Sheet, expected: Dict[str, int]) -> List[str]:
    """Tags whose recorded weight disagrees with a filed expectation."""
    known = SheetIndex.build(sheet)
    off: List[str] = []
    for tag, weight in expected.items():
        parcel = known.get(tag)
        if parcel is None or parcel.weight != weight:
            off.append(tag)
    return off


def missing_tags(sheet: Sheet, tags: Iterable[str]) -> List[str]:
    """Tags asked about that the sheet does not record."""
    known = SheetIndex.build(sheet)
    return [tag for tag in tags if not known.has(tag)]


def audited_weight(sheet: Sheet, tags: Iterable[str]) -> int:
    known = SheetIndex.build(sheet)
    return total_weight(p for p in (known.get(t) for t in tags) if p is not None)
