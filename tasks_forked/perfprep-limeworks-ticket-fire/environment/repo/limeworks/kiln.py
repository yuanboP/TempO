from __future__ import annotations

from limeworks import dress
from limeworks.book import BurnBook
from limeworks.dress import ChargeDressing
from limeworks.errors import UnknownBurn
from limeworks.sheet import DrawSheet, issue_draw
from limeworks.stock import YardStock
from limeworks.stone import StoneLoad


class Kiln:
    def __init__(self, book: BurnBook, yard: YardStock) -> None:
        self.book = book
        self.yard = yard
        self._dressed: dict[object, ChargeDressing] = {}

    def load(self, name: str) -> ChargeDressing:
        dressing = self._dressed.get(name)
        if dressing is None:
            source = self.book.source_for(name)
            dressing = dress.dress_charge(source, self.yard)
            self._dressed[name] = dressing
        return dressing

    def fire(self, name: str, load: StoneLoad) -> DrawSheet:
        return issue_draw(self.load(name), load)

    def bank(self, name: str) -> list[str]:
        dressing = self.load(name)
        rest = 40 + 8 * len(dressing.layers)
        if dressing.damper == "open":
            rest += 15
        return [
            f"damper {dressing.damper}",
            f"rest {rest} min",
            f"eyes {dressing.eyes} hooded",
        ]

    def poke_plan(self, name: str) -> list[tuple[int, int, int]]:
        return list(self.load(name).poke_order)

    def burden_for(self, name: str, load: StoneLoad) -> list[float]:
        sheet = self.fire(name, load)
        return [layer.tonnes for layer in sheet.layers]

    def preview(self, source: str) -> ChargeDressing:
        return self.from_ticket(source)

    def from_ticket(self, source: str) -> ChargeDressing:
        return dress.dress_charge(source, self.yard)

    # -- yard tickets that never enter the book --
