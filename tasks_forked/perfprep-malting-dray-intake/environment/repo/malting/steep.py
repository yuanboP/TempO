"""The clerk's steep book: open a charge, add sacks, close it."""

from __future__ import annotations

from malting.barley import Sack, Slip, Steep
from malting.errors import SteepClosed


class HouseClerk:
    def __init__(self) -> None:
        self._steeps: list[Steep] = []
        self._by_ticket: dict[str, Sack] = {}

    @property
    def steeps(self) -> tuple[Steep, ...]:
        return tuple(self._steeps)

    def sack(self, ticket: str) -> Sack | None:
        return self._by_ticket.get(ticket)


def enter_steep(clerk: HouseClerk, steep: Steep) -> Steep:
    clerk._steeps.append(steep)
    for sack in steep.sacks:
        clerk._by_ticket[sack.ticket] = sack
    return steep


class SteepBook:
    def __init__(self, clerk: HouseClerk, cistern: str) -> None:
        self.clerk = clerk
        self.cistern = cistern
        self._sacks: list[Sack] = []
        self._closed = False

    def add_sack(self, sack: Sack) -> Slip:
        if self._closed:
            raise SteepClosed(self.cistern)
        self._sacks.append(sack)
        return Slip(ticket=sack.ticket, cistern=self.cistern)

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if not self._sacks:
            return
        enter_steep(self.clerk, Steep(cistern=self.cistern, sacks=tuple(self._sacks)))

    def __enter__(self) -> SteepBook:
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        if exc_type is None:
            self.close()
        return False


def log_sack(clerk: HouseClerk, sack: Sack, cistern: str) -> Slip:
    book = SteepBook(clerk, cistern)
    slip = book.add_sack(sack)
    book.close()
    return slip
