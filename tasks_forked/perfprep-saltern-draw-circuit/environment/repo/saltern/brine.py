"""Brine intake records used by the cascade binder and the house floor."""

from dataclasses import dataclass


@dataclass(frozen=True)
class BrineSpec:
    """A receiving-day brine: variety, Baumé cuts, and sky over the pans."""

    variety: str
    intake_baume: float
    target_baume: float
    gypsum_cut: float
    bittern_cut: float
    wind_factor: float
    sky: str


VARIETY_ROWS = {
    "solar": {
        "evap_k": 1.00,
        "density_k": 1.04,
        "rake_base": 3,
        "min_intake": 3.0,
        "max_intake": 12.0,
        "recovery": 0.81,
        "bittern_frac": 0.11,
    },
    "rock": {
        "evap_k": 0.86,
        "density_k": 1.08,
        "rake_base": 2,
        "min_intake": 8.0,
        "max_intake": 18.0,
        "recovery": 0.74,
        "bittern_frac": 0.16,
    },
    "well": {
        "evap_k": 0.93,
        "density_k": 1.06,
        "rake_base": 4,
        "min_intake": 5.0,
        "max_intake": 15.0,
        "recovery": 0.77,
        "bittern_frac": 0.13,
    },
}

SKY_ROWS = {
    "clear": 1.14,
    "haze": 1.00,
    "overcast": 0.76,
}


def variety_row(name):
    try:
        return VARIETY_ROWS[name]
    except KeyError:
        known = ", ".join(sorted(VARIETY_ROWS))
        raise ValueError("unknown brine variety %r (want %s)" % (name, known))


def sky_row(name):
    try:
        return SKY_ROWS[name]
    except KeyError:
        known = ", ".join(sorted(SKY_ROWS))
        raise ValueError("unknown sky %r (want %s)" % (name, known))
