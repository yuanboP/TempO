"""Grade bands the yard sells under."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Band:
    name: str
    rule: str
    price_per_ft: float


DEFAULT_BANDS = (
    Band("select", "clear and dry and long", 6.40),
    Band("shop", "knots <= 2 and dry and length_ft >= 8", 4.15),
    Band("utility", "knots <= 6 and sound", 2.70),
    Band("pallet", "species in [poplar,pine] or wane = heavy", 1.05),
)


def band_named(name, bands=DEFAULT_BANDS):
    for band in bands:
        if band.name == name:
            return band
    raise KeyError(name)
