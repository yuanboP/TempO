from dataclasses import dataclass, field
from typing import Tuple


class UnknownPound(KeyError):
    """Raised when a craft names a pound that is not on the circular."""


class UnknownCraft(KeyError):
    """Raised when a hold names a craft the desk has not turned away."""


class EmptyHold(ValueError):
    """Raised when a hold lists no cargo units."""


class Refused(ValueError):
    """Raised when admit() is called for a craft that does not clear."""


@dataclass(frozen=True)
class Craft:
    id: str
    name: str
    draft: float
    beam: float
    pound_id: str


@dataclass(frozen=True)
class CargoUnit:
    label: str
    draught_relief: float


@dataclass(frozen=True)
class Hold:
    id: str
    craft: Craft
    units: Tuple[CargoUnit, ...] = field(default_factory=tuple)

    def __post_init__(self):
        if not isinstance(self.units, tuple):
            object.__setattr__(self, "units", tuple(self.units))

    @property
    def craft_id(self) -> str:
        return self.craft.id


@dataclass(frozen=True)
class PassageScore:
    craft_id: str
    pound_id: str
    draft: float
    beam: float
    sill_water: float
    chamber_beam: float
    clears: bool
    headroom: float
    sill_margin: float


@dataclass(frozen=True)
class RelodgeTicket:
    hold_id: str
    craft_id: str
    pound_id: str
    draft: float
    beam: float
    sill_water: float
    chamber_beam: float
    clears: bool
    headroom: float
    sill_margin: float
