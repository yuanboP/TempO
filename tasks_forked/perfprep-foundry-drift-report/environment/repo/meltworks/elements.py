"""Element symbols, the names assay labs actually print, and family groupings."""

CANONICAL = (
    "C", "Si", "Mn", "P", "S", "Cr", "Ni", "Mo", "N", "Cu",
    "Ti", "Nb", "V", "Al", "Co", "W", "Pb", "Sn", "As", "Sb", "Bi",
)

ALIASES = {
    "carbon": "C",
    "silicon": "Si",
    "manganese": "Mn",
    "phosphorus": "P",
    "phosphorous": "P",
    "sulphur": "S",
    "sulfur": "S",
    "chrome": "Cr",
    "chromium": "Cr",
    "nickel": "Ni",
    "moly": "Mo",
    "molybdenum": "Mo",
    "nitrogen": "N",
    "copper": "Cu",
    "titanium": "Ti",
    "niobium": "Nb",
    "columbium": "Nb",
    "vanadium": "V",
    "aluminium": "Al",
    "aluminum": "Al",
    "cobalt": "Co",
    "tungsten": "W",
    "wolfram": "W",
    "lead": "Pb",
    "tin": "Sn",
    "arsenic": "As",
    "antimony": "Sb",
    "bismuth": "Bi",
}

FAMILIES = {
    "tramp": ("Pb", "Sn", "As", "Sb", "Bi"),
    "residual": ("Cu", "Co", "W"),
    "stabiliser": ("Ti", "Nb", "V"),
}


def symbol_table():
    """Every name a lab report may use, folded to its canonical symbol."""
    table = {}
    for symbol in CANONICAL:
        table[symbol.lower()] = symbol
    for alias, symbol in ALIASES.items():
        table[alias.lower()] = symbol
    for members in FAMILIES.values():
        for symbol in members:
            table[symbol.lower()] = symbol
    return table


def family_table():
    return {name: tuple(members) for name, members in FAMILIES.items()}


def members_of(family):
    return tuple(FAMILIES[family])
