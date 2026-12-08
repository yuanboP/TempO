"""Germination-floor alley cards written from a posted slate."""

from __future__ import annotations

from maltings import board
from maltings.lots import SteepBook


def alley_cards(alleys: list[str], book: SteepBook) -> list[dict]:
    ticket = board.post_book(book)
    cards = []
    for alley in alleys:
        posted = board.read_slate(ticket)
        cards.append(
            {
                "alley": alley,
                "variety": posted.book.lot.variety,
                "floor_days": posted.book.floor_days,
                "moisture": posted.book.lot.moisture,
                "slate_hand": posted.hand,
            }
        )
    return cards


def rake_passes(passes: list[int], book: SteepBook) -> list[dict]:
    ticket = board.post_book(book)
    rows = []
    for n in passes:
        posted = board.read_slate(ticket)
        rows.append(
            {
                "pass": n,
                "mark": posted.book.lot.mark,
                "protein": posted.book.lot.protein,
                "slate_hand": posted.hand,
            }
        )
    return rows
