from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence, Tuple


@dataclass(frozen=True)
class Bell:
    mark: str
    note: str
    cwt: int
    clapper: str
    cracked: bool
    ring: str
    rope: str


@dataclass(frozen=True)
class PealOrder:
    method: str
    marks: Tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.marks, tuple):
            object.__setattr__(self, "marks", tuple(self.marks))


@dataclass(frozen=True)
class PealLine:
    mark: str
    note: str
    cwt: int
    clapper: str


@dataclass(frozen=True)
class PealSheet:
    method: str
    lines: Tuple[PealLine, ...]
    tenor: str

    def __post_init__(self) -> None:
        if not isinstance(self.lines, tuple):
            object.__setattr__(self, "lines", tuple(self.lines))


class PealError(Exception):
    """Raised when a peal sheet cannot be drawn up."""


def as_marks(marks: Sequence[str]) -> Tuple[str, ...]:
    return tuple(marks)
