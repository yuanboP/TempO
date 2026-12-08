"""The sling stock a yard can draw on."""

from dataclasses import dataclass

DESIGN_FACTOR = 1.25


@dataclass(eq=False)
class Sling:
    code: str
    wll_kg: float
    length_m: float


class NoSlingRated(LookupError):
    """Nothing in stock is rated for the load asked for."""


class Catalog:
    def __init__(self, slings):
        self.slings = tuple(sorted(slings, key=lambda s: (s.wll_kg, s.code)))

    def smallest_rated_for(self, kg):
        for sling in self.slings:
            if sling.wll_kg >= kg:
                return sling
        raise NoSlingRated("nothing in stock rated for %.1f kg" % kg)

    def codes(self):
        return tuple(sling.code for sling in self.slings)

    def __len__(self):
        return len(self.slings)


def yard_stock():
    """The stock every yard is expected to hold."""
    return Catalog(
        [
            Sling("SL-025", 250.0, 1.0),
            Sling("SL-050", 500.0, 1.5),
            Sling("SL-100", 1000.0, 2.0),
            Sling("SL-200", 2000.0, 3.0),
            Sling("SL-400", 4000.0, 4.0),
            Sling("SL-630", 6300.0, 5.0),
            Sling("SL-999", 12000.0, 6.0),
        ]
    )
