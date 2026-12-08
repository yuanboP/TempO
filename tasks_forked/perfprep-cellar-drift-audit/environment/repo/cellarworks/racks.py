"""Racks -- how casks are physically arranged in the warehouse."""

from dataclasses import dataclass, field
from typing import List


@dataclass
class Rack:
    name: str
    codes: List[str] = field(default_factory=list)
    tolerance: float = 0.0
    seasons: int = 4
    aisle: str = "A"

    def size(self):
        return len(self.codes)

    def position_of(self, code):
        try:
            return self.codes.index(code)
        except ValueError:
            return -1
