"""Turn invoice rows from a corn factor into a named lot."""

from __future__ import annotations

from malting.barley import Lot, Sack


def lot_from_rows(name: str, merchant: str, invoice: str, rows: list[dict]) -> Lot:
    sacks = []
    for row in rows:
        sacks.append(
            Sack(
                ticket=str(row["ticket"]),
                maltster=str(row.get("maltster", merchant)),
                stones=float(row["stones"]),
                moisture=float(row["moisture"]),
                variety=str(row["variety"]),
            )
        )
    return Lot(name=name, merchant=merchant, invoice=invoice, sacks=tuple(sacks))
