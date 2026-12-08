from dataclasses import dataclass


@dataclass(frozen=True)
class Ticket:
    ref: str
    origin_mark: str
    tonnes: float
    moisture: float


@dataclass(frozen=True)
class OriginRecord:
    mark: str
    lot: str
    precinct: str


@dataclass(frozen=True)
class YardSheet:
    tickets: tuple
    lot_codes: tuple
    lot_labels: tuple
    lot_precincts: tuple
