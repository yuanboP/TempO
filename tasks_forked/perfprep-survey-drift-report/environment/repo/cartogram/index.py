"""Tag lookup over a sheet."""

from __future__ import annotations

from typing import Dict, Iterable, Optional

from .model import Parcel, Sheet


class SheetIndex:
    """Resolves a parcel tag to the parcel that a sheet records for it.

    A sheet may name the same tag more than once -- a correction filed later in
    the same revision -- and the entry that appears last is the one that counts.
    """

    __slots__ = ("revision", "_by_tag")

    def __init__(self, revision: str, by_tag: Dict[str, Parcel]) -> None:
        self.revision = revision
        self._by_tag = by_tag

    @classmethod
    def build(cls, sheet: Sheet) -> "SheetIndex":
        by_tag: Dict[str, Parcel] = {}
        for parcel in sheet.parcels:
            by_tag[parcel.tag] = parcel
        return cls(sheet.revision, by_tag)

    def get(self, tag: str) -> Optional[Parcel]:
        return self._by_tag.get(tag)

    def has(self, tag: str) -> bool:
        return tag in self._by_tag

    def tags(self) -> Iterable[str]:
        return self._by_tag.keys()

    def parcels(self) -> Iterable[Parcel]:
        return self._by_tag.values()

    def __len__(self) -> int:
        return len(self._by_tag)

    def __contains__(self, tag: object) -> bool:
        return tag in self._by_tag

    def __repr__(self) -> str:
        return "SheetIndex(%r, %d tags)" % (self.revision, len(self._by_tag))


def parcel_at(sheet: Sheet, tag: str) -> Optional[Parcel]:
    """The parcel a sheet records for one tag, or None."""
    return SheetIndex.build(sheet).get(tag)
