"""Canonical forms for analyte codes.

Codes arrive from half a dozen instruments and none of them agree on
punctuation, capitalisation or whether the unit is glued onto the end.
"""

import re

_PUNCT = re.compile(r"[^A-Za-z0-9]+")

_UNIT_SUFFIXES = ("PPM", "PPB", "PCT", "GPT", "OZT")

_SYNONYMS = {
    "IRON": "FE",
    "GOLD": "AU",
    "SILVER": "AG",
    "COPPER": "CU",
    "LEAD": "PB",
    "ZINC": "ZN",
    "NICKEL": "NI",
    "COBALT": "CO",
    "ARSENIC": "AS",
    "SULPHUR": "S",
    "SULFUR": "S",
    "TOTALCARBON": "CTOT",
}


def canonical_code(code):
    """Fold an analyte code to the form the layout keys on."""
    text = _PUNCT.sub("", str(code)).upper()
    for suffix in _UNIT_SUFFIXES:
        if text.endswith(suffix) and len(text) > len(suffix):
            text = text[: -len(suffix)]
            break
    return _SYNONYMS.get(text, text)


def spelled_like(left, right):
    """True when two codes name the same analyte."""
    return canonical_code(left) == canonical_code(right)
