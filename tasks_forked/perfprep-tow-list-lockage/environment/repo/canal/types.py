"""Records kept on the lock-keeper's slate."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ChamberSpec:
    chamber_id: str
    depth: float
    rise: float
    length: float
    beam: float


@dataclass
class Craft:
    craft_id: str
    length: float
    beam: float
    draught: float
    locked: bool = False


@dataclass
class Tow:
    tow_id: str
    crafts: list = field(default_factory=list)


@dataclass(frozen=True)
class LockageTicket:
    craft_id: str
    chamber_id: str
    rise: float
