"""Measured coils coming off the walk."""

from __future__ import annotations

from typing import Iterable, List, Optional


class Coil:
    """A finished coil with its recorded twist sequence."""

    def __init__(
        self,
        sequence: Iterable[str],
        tag: str = "",
        fathoms: Optional[float] = None,
    ):
        self.sequence: List[str] = [str(item) for item in sequence]
        self.tag = tag
        self.fathoms = fathoms

    def __len__(self) -> int:
        return len(self.sequence)

    def __repr__(self) -> str:
        return "Coil(%r, tag=%r)" % (self.sequence, self.tag)
