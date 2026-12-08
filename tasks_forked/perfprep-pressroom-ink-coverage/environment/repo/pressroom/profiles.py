"""Press profiles: the geometry and ink ceiling of a press configuration."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PressProfile:
    """One press configuration as the platemaker describes it."""

    name: str
    sheet_rows: int
    sheet_cols: int
    ink_limit: float
    screen: int


PROFILES = {
    "quarto": PressProfile("quarto", 48, 64, 2.85, 133),
    "folio": PressProfile("folio", 72, 96, 3.40, 175),
}


def profile(name):
    """Look up a press profile by name."""
    try:
        return PROFILES[name]
    except KeyError:
        raise KeyError("unknown press profile: %r" % (name,))


def profile_names():
    return sorted(PROFILES)
