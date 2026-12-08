"""Incubator trays."""

from dataclasses import dataclass


class NoRoom(Exception):
    """Raised when no tray can take a clutch."""


@dataclass(frozen=True)
class Tray:
    id: str
    slots: int

    def __post_init__(self):
        if self.slots <= 0:
            raise ValueError("tray %s has no slots" % self.id)


def total_slots(trays):
    return sum(t.slots for t in trays)


def spacing_for(profile):
    """Extra slots a clutch of this breed needs either side of it."""
    return 2 if profile.heavy else 0
