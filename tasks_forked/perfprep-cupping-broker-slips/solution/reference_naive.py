from pathlib import Path

Path("tea_room/slips.py").write_text(
    '''from dataclasses import dataclass

from tea_room.flight import Flight, lift_flight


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


def issue_broker_slips(room, lots):
    return [slip_from_flight(lift_flight(lot, room)) for lot in lots]
'''
)
