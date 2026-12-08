"""Steep, couch, and kiln stations reading the wall slates."""

from __future__ import annotations

from maltings import board
from maltings.lots import SteepBook


def steep_bays(bays: list[str], book: SteepBook) -> list[dict]:
    ticket = board.post_book(book)
    rows = []
    for bay in bays:
        posted = board.read_slate(ticket)
        rows.append(
            {
                "bay": bay,
                "mark": posted.book.lot.mark,
                "wet_hours": posted.book.wet_hours,
                "air_rests": posted.book.air_rests,
                "slate_hand": posted.hand,
            }
        )
    return rows


def couch_turns(turns: list[tuple[str, int]], book: SteepBook) -> list[dict]:
    ticket = board.post_book(book)
    rows = []
    for alley, hour in turns:
        posted = board.read_slate(ticket)
        rows.append(
            {
                "alley": alley,
                "hour": hour,
                "mark": posted.book.lot.mark,
                "floor_days": posted.book.floor_days,
                "slate_hand": posted.hand,
            }
        )
    return rows


def kiln_draw(drawers: list[str], book: SteepBook) -> list[dict]:
    ticket = board.post_book(book)
    rows = []
    for drawer in drawers:
        posted = board.read_slate(ticket)
        rows.append(
            {
                "drawer": drawer,
                "mark": posted.book.lot.mark,
                "kiln_curve": posted.book.kiln_curve,
                "slate_hand": posted.hand,
            }
        )
    return rows
