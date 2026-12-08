"""Punched-card output."""

from dataclasses import dataclass, field
from typing import List, Tuple


@dataclass
class CardRow:
    """One punched row: which shaft it belongs to and where it starts."""

    tag: str
    shaft: int
    offset: int
    shafts: Tuple[int, ...] = ()


@dataclass
class Cardstack:
    name: str
    warp_ends: int
    rows: List[CardRow] = field(default_factory=list)

    def punch(self):
        """Render the stack as one text line per row."""
        return [
            "%s\t%d\t%d\t%s" % (r.tag, r.shaft, r.offset, ",".join(str(s) for s in r.shafts))
            for r in self.rows
        ]

    def shafts_used(self):
        return sorted({r.shaft for r in self.rows})
