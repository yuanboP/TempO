from oastdeck.deck import Deck
from oastdeck.types import HopLot


def close_shift(deck: Deck, lots: list[tuple[str, HopLot]]) -> list[dict]:
    rows = []
    for name, lot in lots:
        record = deck.dry_named(name, lot)
        rows.append(
            {
                "name": name,
                "ticket_no": record.ticket_no,
                "dry_kg": record.dry_kg,
                "moisture_out": record.moisture_out,
                "hours": record.hours,
            }
        )
    return rows


def shift_peaks(deck: Deck, names: list[str]) -> dict[str, float]:
    return {name: deck.peak_named(name) for name in names}
