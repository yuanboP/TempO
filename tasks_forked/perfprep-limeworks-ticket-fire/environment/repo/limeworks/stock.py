from __future__ import annotations

from dataclasses import dataclass, field


DEFAULT_STONES = ("chalk", "limestone", "marble", "dolomite")


@dataclass
class YardStock:
    stones: frozenset[str] = field(
        default_factory=lambda: frozenset(DEFAULT_STONES)
    )
    coke_on_hand: float = 80.0

    def stocks(self, kind: str) -> bool:
        return kind in self.stones
