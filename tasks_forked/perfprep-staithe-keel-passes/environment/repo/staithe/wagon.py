"""Railway wagons that arrive at the staithe to be tipped."""

from dataclasses import dataclass


GRADES = ("small", "nuts", "best", "steam")


@dataclass(frozen=True)
class Wagon:
    id: str
    chaldrons: int
    grade: str
    colliery: str = "Tyne"

    def __post_init__(self):
        if self.chaldrons < 1:
            raise ValueError("chaldrons must be at least 1")
        if self.grade not in GRADES:
            raise ValueError("unknown grade")
        if not self.id:
            raise ValueError("wagon id is required")


def wagon_ink(wagon):
    """Stable integer ink taken from the wagon's painted marks."""
    h = 0
    for ch in wagon.id:
        h = (h * 31 + ord(ch)) % 97
    for ch in wagon.colliery:
        h = (h * 17 + ord(ch)) % 97
    return (h + wagon.chaldrons * 3 + GRADES.index(wagon.grade) * 11) % 97
