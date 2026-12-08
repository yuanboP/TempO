"""One-off slips written at a single spout or tasting tin."""

from __future__ import annotations

from maltings import board
from maltings.lots import SteepBook


def tasting_tin(tin_id: str, book: SteepBook) -> dict:
    ticket = board.post_book(book)
    posted = board.read_slate(ticket)
    return {
        "tin": tin_id,
        "variety": posted.book.lot.variety,
        "protein": posted.book.lot.protein,
        "slate_hand": posted.hand,
    }


def spout_check(spout: str, book: SteepBook) -> dict:
    ticket = board.post_book(book)
    posted = board.read_slate(ticket)
    return {
        "spout": spout,
        "mark": posted.book.lot.mark,
        "wet_hours": posted.book.wet_hours,
        "slate_hand": posted.hand,
    }
