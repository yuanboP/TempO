"""Swatch records for the pigment bench."""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class Swatch:
    """A mixed swatch: a bench code and the pigment parts that make it."""

    code: str
    pigments: Tuple[Tuple[str, int], ...]

    def total_parts(self):
        return sum(parts for _, parts in self.pigments)


def parse_swatch(code, spec):
    """Read a bench slip such as ``ochre:3 + bone:1`` into a Swatch."""
    pigments = []
    for chunk in spec.split("+"):
        name, _, parts = chunk.strip().partition(":")
        pigments.append((name.strip(), int(parts) if parts.strip() else 1))
    return Swatch(code, tuple(pigments))
