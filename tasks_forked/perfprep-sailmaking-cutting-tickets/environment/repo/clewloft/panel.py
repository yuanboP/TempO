"""A cloth panel: three working edges and which of them join a neighbour."""

from dataclasses import dataclass


EDGES = ("luff", "leech", "foot")


@dataclass(frozen=True)
class Panel:
    """One panel of a suit, given as three edge chords in millimetres."""

    name: str
    luff_mm: int
    leech_mm: int
    foot_mm: int
    joins: frozenset = frozenset()

    def __post_init__(self):
        if not self.name:
            raise ValueError("panel name is required")
        for label, value in (
            ("luff_mm", self.luff_mm),
            ("leech_mm", self.leech_mm),
            ("foot_mm", self.foot_mm),
        ):
            if value <= 0:
                raise ValueError("%s must be positive" % label)
        unknown = set(self.joins) - set(EDGES)
        if unknown:
            raise ValueError("unknown join edges: %s" % ", ".join(sorted(unknown)))
        object.__setattr__(self, "joins", frozenset(self.joins))

    def chord(self, edge):
        if edge == "luff":
            return self.luff_mm
        if edge == "leech":
            return self.leech_mm
        if edge == "foot":
            return self.foot_mm
        raise KeyError(edge)
