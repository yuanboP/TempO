"""Numbered slates the clerk keeps on the malt-house wall."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from maltings.lots import SteepBook

_CLERK = "thirsk-floor-3"

_next_number = 1
_slates: dict[int, "PostedSlate"] = {}


@dataclass(frozen=True)
class SlateTicket:
    number: int


@dataclass(frozen=True)
class PostedSlate:
    book: SteepBook
    hand: str


def _slate_hand(book: SteepBook) -> str:
    parts = [
        _CLERK,
        book.lot.mark.lower(),
        book.lot.variety[:3].upper(),
        f"{book.lot.moisture:.1f}",
        f"{book.lot.protein:.1f}",
        str(book.wet_hours),
        "/".join(str(x) for x in book.air_rests),
        str(book.floor_days),
        "|".join(f"{h}@{c}" for h, c in book.kiln_curve),
    ]
    raw = "#".join(parts)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def post_book(book: SteepBook) -> SlateTicket:
    global _next_number
    number = _next_number
    _next_number += 1
    _slates[number] = PostedSlate(book=book, hand=_slate_hand(book))
    return SlateTicket(number)


def read_slate(ticket: SlateTicket) -> PostedSlate:
    try:
        return _slates[ticket.number]
    except KeyError as exc:
        raise KeyError(f"no slate numbered {ticket.number}") from exc


def reset() -> None:
    global _next_number
    _next_number = 1
    _slates.clear()
