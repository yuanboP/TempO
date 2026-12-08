"""Visiting vessels as the harbour office records them."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Vessel:
    """A boat that has asked for a night on the pontoon."""

    name: str
    class_code: str
    length_m: float
    beam_m: float
    draft_m: float


def from_rows(rows):
    """Build vessels from ``(name, class_code, length, beam, draft)`` tuples."""
    return [Vessel(*row) for row in rows]
