"""The row shape every printed sheet is made of."""

from dataclasses import dataclass


@dataclass(frozen=True)
class RenderedRow:
    cue: str
    fixture: str
    tint: str
    hex: str
    level: int
    watts: float
