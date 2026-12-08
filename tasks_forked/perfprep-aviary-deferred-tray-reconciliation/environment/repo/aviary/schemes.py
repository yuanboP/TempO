"""Scheme rules: what a well-formed encounter record looks like."""

import re

SPECIES = {
    "PARMAJ": "Great Tit",
    "PARCAE": "Blue Tit",
    "ERIRUB": "Robin",
    "TURMER": "Blackbird",
    "FRICOE": "Chaffinch",
    "SYLATR": "Blackcap",
    "PHOPHO": "Common Redstart",
    "ACRSCI": "Sedge Warbler",
    "PRUMOD": "Dunnock",
    "TROTRO": "Wren",
}

#: A ring number is a two-letter scheme prefix and seven digits.
RING_PATTERN = re.compile(r"^[A-Z]{2}-\d{7}$")

AGES = {"1", "2", "3", "4", "5", "6"}

FIELDS = ("ring", "species", "site", "day")


class SchemeError(ValueError):
    """Raised when a record does not satisfy the scheme rules."""


def check_entry(entry):
    """Return a normalised copy of *entry*, or raise :class:`SchemeError`."""
    if not isinstance(entry, dict):
        raise SchemeError("entry is not a record")
    for field in FIELDS:
        if field not in entry:
            raise SchemeError("missing field %r" % (field,))

    ring = str(entry["ring"]).strip().upper()
    if not RING_PATTERN.match(ring):
        raise SchemeError("malformed ring %r" % (entry["ring"],))

    species = str(entry["species"]).strip().upper()
    if species not in SPECIES:
        raise SchemeError("unknown species %r" % (entry["species"],))

    try:
        day = int(entry["day"])
    except (TypeError, ValueError):
        raise SchemeError("unreadable day %r" % (entry["day"],))
    if not 1 <= day <= 366:
        raise SchemeError("day outside the season: %r" % (entry["day"],))

    site = str(entry["site"]).strip().upper()
    if not site:
        raise SchemeError("blank site")

    age = str(entry.get("age", "4")).strip()
    if age not in AGES:
        raise SchemeError("age code %r not in the scheme" % (entry.get("age"),))

    return {
        "ring": ring,
        "species": species,
        "site": site,
        "day": day,
        "age": age,
        "handler": str(entry.get("handler", "")).strip().lower(),
    }


def common_name(species):
    """Return the vernacular name for a six-letter species code."""
    return SPECIES.get(str(species).strip().upper(), "unknown")
