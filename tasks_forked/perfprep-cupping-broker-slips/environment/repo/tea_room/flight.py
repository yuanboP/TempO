from dataclasses import dataclass

from tea_room import tray as traymod


@dataclass(frozen=True)
class Flight:
    lot_id: str
    garden: str
    grade: str
    liquor: int
    infusion: int
    leaf: int
    flush: int


def lift_flight(lot, room=None):
    if room is not None:
        traymod.seat_lot(room.tray, lot)
    tasting = traymod.lay_tray(lot.cups_needed)
    traymod.seat_lot(tasting, lot)
    return Flight(
        lot_id=lot.lot_id,
        garden=lot.garden,
        grade=lot.grade,
        liquor=tasting.liquor_mark(),
        infusion=tasting.infusion_mark(),
        leaf=tasting.leaf_mark(),
        flush=lot.flush,
    )
