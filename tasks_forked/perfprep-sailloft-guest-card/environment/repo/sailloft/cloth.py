"""Canvas panels and the bolts they are cut from."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Panel:
    """One cut of cloth waiting on the loft table."""

    tag: str
    fibre: str
    weave: str
    ounces: float
    warp_count: int
    weft_count: int
    defects: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        object.__setattr__(self, "defects", tuple(self.defects))


@dataclass
class Bolt:
    """A rolled length made of consecutive panels."""

    ticket: str
    panels: list[Panel]
