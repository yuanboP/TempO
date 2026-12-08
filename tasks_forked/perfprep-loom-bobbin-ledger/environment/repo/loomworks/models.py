"""Core objects of the dressing floor: strands and the warps they sit in."""

from dataclasses import dataclass, field
from typing import Iterator, List


@dataclass(frozen=True)
class Strand:
    """One yarn end threaded through the reed at a fixed slot."""

    slot: int
    fibre: str
    twist: int
    dye_lot: str

    def blend_bytes(self) -> bytes:
        """The strand's contribution to any blended reading of its warp."""
        parts = (
            self.fibre.encode("utf-8"),
            str(self.twist).encode("ascii"),
            self.dye_lot.encode("utf-8"),
        )
        return b"\x1f".join(parts)


@dataclass
class Warp:
    """A dressed warp: an ordered set of strands at a given sett."""

    name: str
    sett: int
    strands: List[Strand] = field(default_factory=list)

    def iter_strands(self) -> Iterator[Strand]:
        for strand in sorted(self.strands, key=lambda s: s.slot):
            yield strand

    def anchor(self) -> Strand:
        """The strand the loom is squared against."""
        if not self.strands:
            raise ValueError("warp %r has no strands" % self.name)
        return min(self.strands, key=lambda s: s.slot)

    def width(self) -> int:
        return len(self.strands)


def build_warp(name: str, sett: int, rows) -> Warp:
    """Build a warp from ``(slot, fibre, twist, dye_lot)`` rows."""
    strands = [Strand(slot=int(r[0]), fibre=r[1], twist=int(r[2]), dye_lot=r[3]) for r in rows]
    return Warp(name=name, sett=sett, strands=strands)
