"""Consignment and rake paperwork issued from the malt-house desk."""

from __future__ import annotations

from maltings import board
from maltings.lots import SteepBook


def rake_sheet(alleys: list[str], book: SteepBook) -> list[dict]:
    ticket = board.post_book(book)
    rows = []
    for alley in alleys:
        posted = board.read_slate(ticket)
        rows.append(
            {
                "alley": alley,
                "mark": posted.book.lot.mark,
                "floor_days": posted.book.floor_days,
                "slate_hand": posted.hand,
            }
        )
    return rows


def sack_ticket(stencil: str, book: SteepBook) -> dict:
    ticket = board.post_book(book)
    posted = board.read_slate(ticket)
    return {
        "stencil": stencil,
        "mark": posted.book.lot.mark,
        "variety": posted.book.lot.variety,
        "moisture": posted.book.lot.moisture,
        "protein": posted.book.lot.protein,
        "wet_hours": posted.book.wet_hours,
        "floor_days": posted.book.floor_days,
        "kiln_curve": posted.book.kiln_curve,
        "slate_hand": posted.hand,
    }
