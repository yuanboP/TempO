"""Readable summaries built off a survey sheet."""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional

from .index import SheetIndex, parcel_at
from .model import Sheet


def coverage_report(sheet: Sheet, tags: Iterable[str]) -> Dict[str, int]:
    """Weight recorded per band, restricted to the tags asked for."""
    known = SheetIndex.build(sheet)
    totals: Dict[str, int] = {}
    for tag in tags:
        parcel = known.get(tag)
        if parcel is None:
            continue
        totals[parcel.band] = totals.get(parcel.band, 0) + parcel.weight
    return totals


def overlap_report(previous: Sheet, current: Sheet) -> Dict[str, List[str]]:
    """Tags the current revision keeps from the previous one, and those it does not."""
    prior = SheetIndex.build(previous)
    kept: List[str] = []
    fresh: List[str] = []
    for parcel in current.parcels:
        if prior.has(parcel.tag):
            kept.append(parcel.tag)
        else:
            fresh.append(parcel.tag)
    return {"kept": kept, "fresh": fresh}


def heaviest_in_band(sheet: Sheet, band: str) -> Optional[str]:
    """Tag of the heaviest parcel filed under one band."""
    known = SheetIndex.build(sheet)
    winner = None
    for parcel in known.parcels():
        if parcel.band != band:
            continue
        if winner is None or parcel.weight > winner.weight:
            winner = parcel
    return None if winner is None else winner.tag


def band_of(sheet: Sheet, tag: str) -> Optional[str]:
    """Band a sheet files one tag under."""
    parcel = parcel_at(sheet, tag)
    return None if parcel is None else parcel.band
