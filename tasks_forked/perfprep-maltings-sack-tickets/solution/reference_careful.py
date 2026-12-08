#!/usr/bin/env python3
"""Self-applying careful reference: post the book once, then read the slate."""

from pathlib import Path

FN = '''
def sack_tickets(stencils, book):
    ticket = board.post_book(book)
    rows = []
    for stencil in stencils:
        posted = board.read_slate(ticket)
        rows.append(
            {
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
        )
    return rows
'''


def apply() -> None:
    path = Path("maltings/jobs.py")
    src = path.read_text()
    marker = "def sack_tickets("
    if marker in src:
        start = src.index(marker)
        rest = src[start:]
        nxt = rest.find("\ndef ", 1)
        src = src[:start] + (rest[nxt + 1:] if nxt != -1 else "")
    src = src.rstrip() + "\n\n" + FN.lstrip()
    if not src.endswith("\n"):
        src += "\n"
    path.write_text(src)


apply()
