"""Assign clutches to incubator trays."""

from dataclasses import dataclass
import datetime

from . import profiles
from . import trays as trays_mod


@dataclass(frozen=True)
class Clutch:
    code: str
    breed: str
    eggs: int
    set_on: datetime.date


@dataclass(frozen=True)
class Placement:
    clutch: Clutch
    tray: str
    slots: int


class Session:
    """One planning session against a site's store and its trays."""

    def __init__(self, store, trays):
        self.store = store
        self.trays = list(trays)


def plan(session, clutches):
    """Place every clutch in a tray, earliest set date first."""
    book = profiles.load_book(session.store)
    free = {t.id: t.slots for t in session.trays}
    placements = []
    for clutch in sorted(clutches, key=lambda c: (c.set_on, c.code)):
        profile = book.profile(clutch.breed)
        need = clutch.eggs + trays_mod.spacing_for(profile)
        for tray in session.trays:
            if free[tray.id] >= need:
                free[tray.id] -= need
                placements.append(Placement(clutch=clutch, tray=tray.id, slots=need))
                break
        else:
            raise trays_mod.NoRoom(clutch.code)
    return placements


def estimate_single(session, clutch):
    """Latest day this one clutch is expected to be off the tray."""
    days = profiles.incubation_days_for(session.store, clutch.breed)
    drift = profiles.tolerance_for(session.store, clutch.breed)
    return clutch.set_on + datetime.timedelta(days=days + drift)
