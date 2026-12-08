"""Keels waiting under the spouts."""

from dataclasses import dataclass, field


@dataclass
class Keel:
    name: str
    berth: str
    capacity: int
    loaded: int = 0
    wagon_ids: list = field(default_factory=list)

    def can_take(self, chaldrons):
        return self.loaded + chaldrons <= self.capacity

    def accept(self, wagon):
        if not self.can_take(wagon.chaldrons):
            raise ValueError("keel is full")
        self.loaded += wagon.chaldrons
        self.wagon_ids.append(wagon.id)
