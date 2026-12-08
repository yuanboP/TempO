"""Published rate cards."""

from dataclasses import dataclass, field, replace

from . import compiler


@dataclass
class Band:
    max_kg: int
    cents_per_kg: int


@dataclass
class RateCard:
    code: str
    bands: tuple
    zone_uplift: dict
    accessorials: tuple = ()
    _ladder: object = field(default=None, init=False, repr=False, compare=False)

    def compiled(self):
        """The compiled form of this card."""
        if self._ladder is None:
            self._ladder = compiler.compile_card(self)
        return self._ladder


def apply_accessorials(card, codes):
    """Return a card whose standing accessorial set is ``codes``."""
    return replace(card, accessorials=tuple(codes))
