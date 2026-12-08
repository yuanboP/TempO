from __future__ import annotations

from dataclasses import dataclass

from slateyard.models import Bargain
from slateyard.veins import royalty_pence_per_square

PENCE_PER_POUND = 240


@dataclass(frozen=True)
class RoyaltyReturn:
    sett_id: str
    bargain_no: int
    slab_count: int
    face_total: int
    pence_due: int
    stamp: str

    def as_pounds(self) -> str:
        pounds, rem = divmod(self.pence_due, PENCE_PER_POUND)
        shillings, pence = divmod(rem, 12)
        return f"{pounds}l {shillings}s {pence}d"


def issue_royalty_return(bargain: Bargain) -> RoyaltyReturn:
    stamp = bargain.stamp
    pence = 0
    for slab in bargain.slabs:
        pence += royalty_pence_per_square(slab.vein) * slab.face_area()
    return RoyaltyReturn(
        sett_id=bargain.sett_id,
        bargain_no=bargain.bargain_no,
        slab_count=bargain.slab_count(),
        face_total=bargain.face_total(),
        pence_due=pence,
        stamp=stamp,
    )
