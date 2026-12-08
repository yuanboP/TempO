from __future__ import annotations

from oast.ledger import compile_merchant_book
from oast.models import DailySlate


def daily_slate(lots):
    book = compile_merchant_book()
    names = []
    floors = []
    gardens = []
    seen_floor = set()
    seen_garden = set()
    n = 0
    for lot in lots:
        card = book.card(lot.variety)
        if card is None:
            continue
        n += 1
        names.append(card.name)
        if card.floor not in seen_floor:
            seen_floor.add(card.floor)
            floors.append(card.floor)
        if lot.garden and lot.garden not in seen_garden:
            seen_garden.add(lot.garden)
            gardens.append(lot.garden)
    return DailySlate(
        variety_names=tuple(names),
        floors_in_use=tuple(floors),
        lot_count=n,
        gardens=tuple(gardens),
    )
