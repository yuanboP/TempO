"""The loft desk holds the raised stretch cards the cutters work from."""

from __future__ import annotations

from .cards import StretchIndex, raise_card


class LoftDesk:
    def __init__(self, cards: dict[str, dict]):
        self._specs = {name: dict(spec) for name, spec in cards.items()}
        self._indexes = {name: raise_card(spec) for name, spec in self._specs.items()}

    def card_names(self) -> list[str]:
        return sorted(self._indexes)

    def spec_for(self, name: str) -> dict:
        return self._specs[name]

    def card(self, name: str) -> StretchIndex:
        return self._indexes[name]

    def grade(self, name: str, panel) -> dict:
        return self.card(name).score(panel)

    def adopt(self, name: str, spec: dict) -> None:
        self._specs[name] = dict(spec)
        self._indexes[name] = raise_card(spec)
