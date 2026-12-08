"""Culverts that carry water under an estuary causeway."""

from __future__ import annotations


class Culvert:
    """A named barrel under the bank, with a reach (in chain-lengths)."""

    def __init__(self, name: str, reach: int) -> None:
        if not name:
            raise ValueError("culvert needs a name")
        if reach < 1:
            raise ValueError("reach must be at least 1")
        self.name = name
        self.reach = reach
        self.flow = 0

    def __repr__(self) -> str:
        return f"Culvert({self.name!r}, reach={self.reach})"
