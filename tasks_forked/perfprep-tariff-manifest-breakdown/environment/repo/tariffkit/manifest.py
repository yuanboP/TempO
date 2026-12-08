"""Manifest-level reporting."""

from dataclasses import dataclass

from .cards import apply_accessorials
from .compiler import compile_card, price_line
from .tables import LADDER_CEILING_KG


@dataclass
class CardSummary:
    card_code: str
    standing_codes: tuple
    zones: tuple
    ceiling_cents: dict


def summarise_card(card, standing_codes=()):
    """Describe ``card`` as it prices with ``standing_codes`` in force."""
    tariff = compile_card(apply_accessorials(card, standing_codes))
    ceiling = {}
    for zone in tariff.zones():
        base, surcharge = price_line(tariff, zone, LADDER_CEILING_KG)
        ceiling[zone] = base + surcharge
    return CardSummary(
        tariff.card_code, tariff.accessorials, tariff.zones(), ceiling
    )


def zone_spread(card, standing_codes=()):
    """Gap between the dearest and cheapest zone at the ladder ceiling."""
    ceiling = summarise_card(card, standing_codes).ceiling_cents
    return max(ceiling.values()) - min(ceiling.values())
