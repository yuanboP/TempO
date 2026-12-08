from __future__ import annotations

from belfry.loft import LoftCard
from belfry.parish import ParishBook
from belfry.types import Bell


class Tower:
    def __init__(self, parish: ParishBook) -> None:
        self.parish = parish
        self.card = LoftCard()
        self.opened = False

    def open_for_practice(self) -> "Tower":
        self.card.replace(self.parish.list_register())
        self.opened = True
        return self

    def close(self) -> None:
        self.card.replace([])
        self.opened = False

    def note_amendment(self, bell: Bell) -> None:
        self.parish.put(bell)
        if self.opened:
            self.card.put(bell)
