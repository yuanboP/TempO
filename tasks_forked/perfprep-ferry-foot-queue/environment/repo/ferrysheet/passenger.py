from dataclasses import dataclass


@dataclass(frozen=True)
class Passenger:
    name: str
    fare_class: str
    origin: str = ""


@dataclass(frozen=True)
class WalkOn:
    passenger: Passenger
    arrived_at: int
    has_cycle: bool = False


@dataclass(frozen=True)
class Chit:
    name: str
    fare: int
    cycle: bool
    route: str
