from __future__ import annotations

from oast.ledger import compile_merchant_book
from oast.models import BaleTicket

KG_PER_POCKET = 76.0


def pockets_for_weight(green_kg):
    if green_kg <= 0:
        return 0
    n = int(round(green_kg / KG_PER_POCKET))
    return max(1, n)


def cut_tickets(lots):
    book = compile_merchant_book()
    tickets = []
    for lot in lots:
        card = book.card(lot.variety)
        if card is None:
            continue
        tickets.append(
            BaleTicket(
                lot_id=lot.lot_id,
                variety=card.name,
                green_kg=lot.green_kg,
                pocket_count=pockets_for_weight(lot.green_kg),
            )
        )
    return tickets
