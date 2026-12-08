from __future__ import annotations

from dataclasses import dataclass

from slateyard.models import Bargain


@dataclass(frozen=True)
class WharfNote:
    vessel: str
    destination: str
    bargain_no: int
    slab_count: int
    face_total: int
    stamp: str


def issue_wharf_note(bargain: Bargain) -> WharfNote:
    stamp = bargain.stamp
    return WharfNote(
        vessel=bargain.vessel,
        destination=bargain.destination,
        bargain_no=bargain.bargain_no,
        slab_count=bargain.slab_count(),
        face_total=bargain.face_total(),
        stamp=stamp,
    )
