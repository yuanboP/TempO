from dataclasses import dataclass


@dataclass(frozen=True)
class Stage:
    kind: str
    hours: float
    temp_c: float | None


@dataclass(frozen=True)
class KilnCard:
    stages: tuple[Stage, ...]
    air_pct: int
    peak_c: float
    duration_h: float
    setpoints: tuple[float, ...]


@dataclass(frozen=True)
class HopLot:
    ticket_no: str
    variety: str
    wet_kg: float
    moisture_in: float


@dataclass(frozen=True)
class DryRecord:
    ticket_no: str
    variety: str
    dry_kg: float
    moisture_out: float
    peak_c: float
    hours: float
    air_pct: int
