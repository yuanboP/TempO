from __future__ import annotations

from oast.ledger import compile_merchant_book
from oast.models import KilnCharge

_FLOOR_ORDER = ("lower", "upper")


def plan_charges(lots):
    book = compile_merchant_book()
    buckets = {floor: [] for floor in _FLOOR_ORDER}
    draughts = {}
    for lot in lots:
        card = book.card(lot.variety)
        if card is None:
            continue
        buckets[card.floor].append(lot.lot_id)
        draughts[card.floor] = card.draught
    charges = []
    for floor in _FLOOR_ORDER:
        ids = buckets[floor]
        if ids:
            charges.append(KilnCharge(floor, tuple(ids), draughts[floor]))
    return charges


def floor_for(lots):
    book = compile_merchant_book()
    mapping = {}
    for lot in lots:
        card = book.card(lot.variety)
        if card is None:
            continue
        mapping[lot.lot_id] = card.floor
    return mapping
