from dataclasses import dataclass

from tea_room.flight import Flight


@dataclass(frozen=True)
class BrokerSlip:
    lot_id: str
    garden: str
    grade: str
    liquor: int
    infusion: int
    leaf: int
    flush: int


def slip_from_flight(flight):
    if not isinstance(flight, Flight):
        raise TypeError("slip_from_flight expects a Flight")
    return BrokerSlip(
        lot_id=flight.lot_id,
        garden=flight.garden,
        grade=flight.grade,
        liquor=flight.liquor,
        infusion=flight.infusion,
        leaf=flight.leaf,
        flush=flight.flush,
    )
