from __future__ import annotations

from oast.models import VarietyCard
from oast.varieties import normalize

# Merchant plates transcribed from the factor's bound volume. Each line is
# one variety: code | common name | alpha band | oils | floor | hair | draught.
_PLATES = """
# garden hops, Kent and the Hallertau
FUG|Fuggle|4-5.5%|earthy, mild|lower|fine|slow
GLD|Goldings|4-6%|spicy, honey|lower|fine|slow
CSC|Cascade|4.5-7%|citrus, floral|upper|coarse|brisk
NBR|Northern Brewer|8-10%|mint, wood|upper|coarse|brisk
HAL|Hallertau|3.5-5.5%|floral, herbal|lower|fine|slow
CHK|Chinook|12-14%|pine, grapefruit|upper|coarse|brisk
SAZ|Saaz|3-4.5%|herbal, spice|lower|fine|slow
MAG|Magnum|12-16%|clean, resin|upper|coarse|brisk
WIL|Willamette|4-6%|floral, spice|lower|fine|slow
CEN|Centennial|9-11.5%|citrus, pine|upper|coarse|brisk
EKG|East Kent Goldings|4-6%|spicy, honey|lower|fine|slow
STY|Styrian Golding|4.5-6%|resin, earth|lower|fine|slow
TET|Target|9.5-12.5%|sage, spice|upper|coarse|brisk
BRO|Bramling Cross|5-7%|blackcurrant|lower|fine|slow
PHO|Phoenix|8-12%|spicy, molasses|upper|coarse|brisk
FIR|First Gold|6-8.5%|spicy, marmalade|lower|fine|slow
ADV|Admiral|13-16%|resin, citrus|upper|coarse|brisk
PRO|Progress|5-7.5%|earth, sweet|lower|fine|slow
"""


class Book:
    def __init__(self, cards):
        self._cards = dict(cards)

    def card(self, code):
        key = normalize(code)
        return self._cards.get(key)

    def __contains__(self, code):
        return normalize(code) in self._cards

    def __len__(self):
        return len(self._cards)

    def codes(self):
        return tuple(sorted(self._cards))


def _parse_plate(line):
    parts = [p.strip() for p in line.split("|")]
    if len(parts) != 7:
        raise ValueError("plate line is not 7 fields: %r" % (line,))
    code, name, alpha, oils, floor, hair, draught = parts
    if floor not in ("lower", "upper"):
        raise ValueError("unknown kiln floor %r" % (floor,))
    if draught not in ("slow", "brisk"):
        raise ValueError("unknown draught %r" % (draught,))
    return VarietyCard(
        code=code,
        name=name,
        alpha=alpha,
        oils=oils,
        floor=floor,
        hair=hair,
        draught=draught,
    )


def compile_merchant_book():
    cards = {}
    for raw in _PLATES.splitlines():
        raw = raw.strip()
        if not raw or raw.startswith("#"):
            continue
        card = _parse_plate(raw)
        cards[card.code] = card
    if not cards:
        raise RuntimeError("merchant plates are empty")
    return Book(cards)


def card_for(code):
    """Return the merchant card for a single variety code, or None."""
    return compile_merchant_book().card(code)
