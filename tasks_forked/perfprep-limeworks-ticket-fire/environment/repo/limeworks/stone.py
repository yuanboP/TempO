from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StoneLoad:
    kind: str
    tonnes: float
    moisture_pct: float = 4.0

    def __post_init__(self) -> None:
        if self.tonnes <= 0:
            raise ValueError("load must carry stone")
        if self.moisture_pct < 0:
            raise ValueError("moisture cannot be negative")
