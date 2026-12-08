from dataclasses import dataclass


@dataclass(frozen=True)
class Pocket:
    label: str
    variety: str
    green_kg: float
    moisture: float


@dataclass(frozen=True)
class Reading:
    label: str
    variety: str
    moisture: float
    dry_kg: float


@dataclass(frozen=True)
class FloorTicket:
    floor_id: str
    grower: str
    pockets: tuple
