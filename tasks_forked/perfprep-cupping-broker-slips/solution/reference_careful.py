from pathlib import Path

Path("tea_room/slips.py").write_text(
    '''from dataclasses import dataclass

from tea_room.flight import Flight
from tea_room.tray import seat_lot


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
    slips = []
    tray = room.tray
    for lot in lots:
        seat_lot(tray, lot)
        slips.append(
            BrokerSlip(
                lot_id=lot.lot_id,
                garden=lot.garden,
                grade=lot.grade,
                liquor=tray.liquor_mark(),
                infusion=tray.infusion_mark(),
                leaf=tray.leaf_mark(),
                flush=lot.flush,
            )
        )
    return slips
'''
)
