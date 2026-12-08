"""Seasoned stave blanks hanging in the loft."""

from dataclasses import dataclass

from .croze import Croze

GRADES = ("white-oak", "chestnut", "acacia", "red-oak")


@dataclass(frozen=True)
class Billet:
    """One hanging blank. The croze on it is the loft's handle."""

    croze: Croze
    grade: str
    pocket: int
    length_in: int

    def __post_init__(self):
        if self.grade not in GRADES:
            raise ValueError("unknown grade %r" % (self.grade,))
        if self.pocket < 0:
            raise ValueError("pocket must be >= 0")
        if self.length_in <= 0:
            raise ValueError("length_in must be positive")
