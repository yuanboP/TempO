"""Quoting a manifest against a published card."""

from dataclasses import dataclass

from .compiler import price_line


@dataclass
class Quote:
    reference: str
    zone: str
    total_cents: int


def quote_shipments(card, shipments):
    """Quote every movement in ``shipments`` against ``card``."""
    ladder = card.compiled()
    quotes = []
    for shipment in shipments:
        priced = ladder.with_accessorials(shipment.codes)
        base, surcharge = price_line(priced, shipment.zone, shipment.billable_kg)
        quotes.append(Quote(shipment.reference, shipment.zone, base + surcharge))
    return quotes


def manifest_total(card, shipments):
    """Total of every quote on the manifest."""
    return sum(quote.total_cents for quote in quote_shipments(card, shipments))
