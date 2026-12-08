from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass(frozen=True)
class Slab:
    tally_mark: str
    vein: str
    bed: str
    length_in: int
    width_in: int
    thickness_in: int
    mottling: str
    dresser: str

    def face_area(self) -> int:
        return self.length_in * self.width_in

    def payload(self) -> bytes:
        parts = [
            self.tally_mark,
            self.vein,
            self.bed,
            str(self.length_in),
            str(self.width_in),
            str(self.thickness_in),
            self.mottling,
            self.dresser,
        ]
        return "|".join(parts).encode("utf-8")


@dataclass
class Sett:
    sett_id: str
    parish: str
    agent: str


@dataclass
class Bargain:
    sett_id: str
    bargain_no: int
    vessel: str
    destination: str
    slabs: List[Slab] = field(default_factory=list)
    _stamp: Optional[str] = field(default=None, repr=False, compare=False)

    @property
    def stamp(self) -> str:
        if self._stamp is None:
            from slateyard import sealing

            self._stamp = sealing.walk_bargain(self.slabs)
        return self._stamp

    def slab_count(self) -> int:
        return len(self.slabs)

    def face_total(self) -> int:
        return sum(s.face_area() for s in self.slabs)


@dataclass(frozen=True)
class Ticket:
    tally_mark: str
    vein: str
    length_in: int
    width_in: int
    thickness_in: int
    bargain_stamp: str
