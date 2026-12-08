"""A yard is an ordered stand of hives on one piece of ground."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List

from .hives import Hive, Observation


class UnknownHive(KeyError):
    """Raised when a tag does not stand in this yard."""


@dataclass
class Yard:
    name: str
    hives: List[Hive] = field(default_factory=list)

    def add(self, hive: Hive) -> None:
        self.hives.append(hive)

    def hives_in_slot_order(self) -> List[Hive]:
        return sorted(self.hives, key=lambda h: (h.slot, h.tag))

    def hive(self, tag: str) -> Hive:
        for hive in self.hives:
            if hive.tag == tag:
                return hive
        raise UnknownHive(tag)

    def tags(self) -> List[str]:
        return [h.tag for h in self.hives_in_slot_order()]


def observations_by_tag(
    pairs: Iterable[tuple],
) -> Dict[str, List[Observation]]:
    """Fold ``(tag, Observation)`` pairs into a per-hive mapping."""
    folded: Dict[str, List[Observation]] = {}
    for tag, obs in pairs:
        folded.setdefault(tag, []).append(obs)
    return folded
