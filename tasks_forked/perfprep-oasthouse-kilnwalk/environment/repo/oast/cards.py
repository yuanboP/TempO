from dataclasses import dataclass


@dataclass(frozen=True)
class Station:
    """One stop on a dryer walk: kiln floor, hour of the cure, cowl mark."""

    floor: int
    hour: int
    cowl_point: str


@dataclass(frozen=True)
class Card:
    lot: str
    variety: str
    floor: int
    hour: int
    cowl_point: str
    moisture_in: int
    cure: str
    finishing: bool


def card_from(fields, station):
    """Fill a station card from a bag of slip fields."""
    finish = int(fields["finish_floor"])
    return Card(
        lot=fields["lot"],
        variety=fields["variety"],
        floor=station.floor,
        hour=station.hour,
        cowl_point=station.cowl_point,
        moisture_in=int(fields["moisture_in"]),
        cure=fields["cure"],
        finishing=station.floor == finish,
    )
