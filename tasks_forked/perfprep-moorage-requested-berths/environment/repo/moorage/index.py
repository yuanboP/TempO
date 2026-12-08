"""Berth codes, service names and the slot mapping built from them."""

from collections import namedtuple

#: Service names that different agents write differently, in normalised form.
SERVICE_ALIASES = {
    "shorepower": ("shorepower", "coldironing", "hvsc"),
    "bunkering": ("bunkering", "fuel", "hfo"),
    "potablewater": ("potablewater", "water", "freshwater"),
    "wastereception": ("wastereception", "slops", "garbage"),
    "crane": ("crane", "gantry", "derrick"),
    "ropegang": ("ropegang", "linesmen", "mooringgang"),
}

#: Metres of berth length swallowed by the fendering at each end.
FENDER_ALLOWANCE = {
    "standard": 3.0,
    "cell": 4.5,
    "arch": 2.0,
    "pneumatic": 6.0,
    "cone": 3.5,
}

Slot = namedtuple("Slot", "berth ordinal usable_length_m services")


class BerthUnknown(LookupError):
    """Raised when a code names no berth on the quay."""


def normalise_code(code):
    """Fold a berth or service name to its canonical spelling."""
    return "".join(ch for ch in str(code) if ch.isalnum()).upper()


def expand_services(names):
    """Return every spelling of every service in ``names``."""
    out = set()
    for raw in names:
        key = normalise_code(raw).lower()
        out.add(key)
        for canonical, spellings in SERVICE_ALIASES.items():
            if key == canonical or key in spellings:
                out.add(canonical)
                out.update(spellings)
    return frozenset(out)


def usable_length(berth):
    """Berth length left over once the fendering is deducted."""
    allowance = FENDER_ALLOWANCE.get(berth.fender_class, 3.0)
    return round(berth.length_m - allowance, 3)


def build_index(berths):
    """Map every berth code in ``berths`` to its slot."""
    index = {}
    for ordinal, berth in enumerate(berths):
        index[normalise_code(berth.code)] = Slot(
            berth=berth,
            ordinal=ordinal,
            usable_length_m=usable_length(berth),
            services=expand_services(berth.services),
        )
    return index


def resolve_berth(berths, code):
    """Return the slot in ``berths`` registered under ``code``."""
    try:
        return build_index(berths)[normalise_code(code)]
    except KeyError:
        raise BerthUnknown(code) from None


def duplicate_codes(berths):
    """Codes that appear on more than one berth in ``berths``."""
    seen, dupes = set(), []
    for berth in berths:
        code = normalise_code(berth.code)
        if code in seen:
            dupes.append(code)
        seen.add(code)
    return tuple(dupes)
