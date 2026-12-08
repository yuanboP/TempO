"""Wooden lasts and the finishing stand they rest on between jobs."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass
class HatBlock:
    size_cm: int
    last_id: int
    pins: List[tuple] = field(default_factory=list)
    chalk: List[str] = field(default_factory=list)

    @staticmethod
    def of_size(size_cm: int) -> "HatBlock":
        return turn_last(size_cm)

    def wipe(self) -> None:
        self.pins.clear()
        self.chalk.clear()

    def circumference_cm(self) -> int:
        return self.size_cm


finishing_stand: List[HatBlock] = []
_next_last_id = 1


def turn_last(size_cm: int) -> HatBlock:
    global _next_last_id
    if size_cm < 48 or size_cm > 66:
        raise ValueError("size_cm out of range: %s" % size_cm)
    last_id = _next_last_id
    _next_last_id += 1
    grain = tuple((i * size_cm) % 17 for i in range(48))
    last = HatBlock(size_cm=size_cm, last_id=last_id)
    last.chalk.append("grain:%s" % sum(grain))
    last.wipe()
    return last


def take_last(size_cm: int) -> HatBlock:
    for i, last in enumerate(finishing_stand):
        if last.size_cm == size_cm:
            return finishing_stand.pop(i)
    return turn_last(size_cm)


def place_last(last: HatBlock) -> None:
    last.wipe()
    finishing_stand.append(last)
