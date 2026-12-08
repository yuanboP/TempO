"""Marks on a ropewalk: yarns and the bundles they are laid into."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Yarn:
    """A single yarn on the whirl."""

    mark: str
    fathoms: float
    ply: int = 1
    parts: tuple = field(default_factory=tuple)

    def __post_init__(self):
        if self.fathoms < 0:
            raise ValueError("fathoms must be non-negative")
        if self.ply < 1:
            raise ValueError("ply must be at least 1")
        object.__setattr__(self, "parts", tuple(self.parts))


@dataclass(frozen=True)
class Bundle:
    """A strand, hawser, or cable — yarns laid together under one mark."""

    mark: str
    parts: tuple
    kind: str = "strand"

    def __post_init__(self):
        if self.kind not in {"strand", "hawser", "cable", "shroud"}:
            raise ValueError("unknown bundle kind: %r" % (self.kind,))
        object.__setattr__(self, "parts", tuple(self.parts))


def is_yarn(node):
    return isinstance(node, Yarn)


def iter_parts(node):
    return tuple(node.parts)
