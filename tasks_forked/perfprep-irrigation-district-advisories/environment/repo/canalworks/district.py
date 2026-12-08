"""District and gate records."""

from collections import namedtuple

Gate = namedtuple("Gate", "name tag crest target")
District = namedtuple("District", "code name gates")

_REGISTRY = {
    "WB": ("West Bank Main", [
        ("Aldergrove", "WB-01", 14.2, 11.50),
        ("Bissett Cut", "WB-02", 13.8, 11.20),
        ("Corriden", "WB-03", 14.5, 10.90),
        ("Dunmarra", "WB-04", 13.6, 11.80),
        ("Ellerby", "WB-05", 14.0, 10.40),
        ("Fenwick Drop", "WB-06", 13.9, 12.10),
        ("Garrowby", "WB-07", 14.4, 11.05),
        ("Halloran", "WB-08", 13.7, 10.75),
        ("Ingleside", "WB-09", 14.1, 12.30),
        ("Jarrahdale", "WB-10", 13.5, 11.60),
        ("Kelnmore", "WB-11", 14.3, 10.20),
        ("Lockridge", "WB-12", 13.4, 12.55),
        ("Merribee", "WB-13", 14.6, 11.35),
        ("Norbeck", "WB-14", 13.3, 10.95),
    ]),
    "EB": ("East Bank Branch", [
        ("Padstow", "EB-01", 12.9, 11.10),
        ("Quarrion", "EB-02", 13.1, 10.60),
        ("Redhill", "EB-03", 12.7, 11.90),
        ("Stanmore", "EB-04", 13.3, 12.20),
        ("Tarwin", "EB-05", 12.8, 10.85),
        ("Ulverstone", "EB-06", 13.0, 11.45),
    ]),
    "NR": ("North Relief", [
        ("Vanmoor", "NR-01", 11.9, 10.30),
        ("Wandella", "NR-02", 12.2, 11.70),
        ("Yellangip", "NR-03", 12.0, 10.95),
        ("Zetland", "NR-04", 12.4, 12.05),
        ("Ambrose Tail", "NR-05", 11.7, 11.15),
    ]),
}


class UnknownDistrict(KeyError):
    """Raised when a district code is not in the registry."""


def district_codes():
    """Every district code the registry knows, in sorted order."""
    return sorted(_REGISTRY)


def load_district(code):
    """The :class:`District` registered under *code*."""
    if code not in _REGISTRY:
        raise UnknownDistrict(code)
    name, rows = _REGISTRY[code]
    gates = [Gate(n, t, c, tg) for (n, t, c, tg) in rows]
    return District(code, name, gates)
