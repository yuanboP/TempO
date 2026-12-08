"""Thin client for the southern survey archive."""

_CONSTELLATIONS = (
    "Carina", "Vela", "Dorado", "Tucana", "Pavo", "Ara", "Lupus", "Grus",
)

_LETTERS = "OBAFGKM"


def _build_source():
    rows = {}
    for i in range(600):
        designation = "HD %d" % (10000 + i * 7)
        rows[designation] = {
            "designation": designation,
            "spectral_class": _LETTERS[i % 7] + str(i % 10),
            "magnitude": round(2.0 + (i % 53) * 0.13, 2),
            "constellation": _CONSTELLATIONS[i % len(_CONSTELLATIONS)],
        }
    return rows


_SOURCE = _build_source()


class UnknownDesignation(KeyError):
    pass


def fetch_records(designations):
    """Ask the archive for a group of designations and return their rows."""
    wanted = list(designations)
    for designation in wanted:
        if designation not in _SOURCE:
            raise UnknownDesignation(designation)
    return {d: dict(_SOURCE[d]) for d in wanted}


def catalogue_size():
    return len(_SOURCE)
