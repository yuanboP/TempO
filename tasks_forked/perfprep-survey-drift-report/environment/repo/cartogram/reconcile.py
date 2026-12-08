"""Comparing one revision of a survey against the next."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

from .index import SheetIndex
from .model import Sheet


@dataclass(frozen=True)
class Reconciliation:
    previous: str
    current: str
    entered: Tuple[str, ...]
    retired: Tuple[str, ...]
    rebanded: Tuple[str, ...]

    def is_quiet(self) -> bool:
        return not (self.entered or self.retired or self.rebanded)


def reconcile(previous: Sheet, current: Sheet) -> Reconciliation:
    """Which tags entered, left, or changed band between two revisions."""
    before = SheetIndex.build(previous)
    after = SheetIndex.build(current)

    entered: List[str] = []
    rebanded: List[str] = []
    for tag in after.tags():
        was = before.get(tag)
        now = after.get(tag)
        if was is None:
            entered.append(tag)
        elif was.band != now.band:
            rebanded.append(tag)

    retired = [tag for tag in before.tags() if not after.has(tag)]

    return Reconciliation(
        previous=previous.revision,
        current=current.revision,
        entered=tuple(entered),
        retired=tuple(retired),
        rebanded=tuple(rebanded),
    )


def carried_tags(previous: Sheet, current: Sheet) -> Tuple[str, ...]:
    """Tags present in both revisions, in the order the current sheet lists them."""
    before = SheetIndex.build(previous)
    return tuple(parcel.tag for parcel in current.parcels if before.has(parcel.tag))
