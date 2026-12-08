"""A single lock chamber and the procedure that puts water in it."""

from canal.errors import (
    AlreadyLocked,
    ChamberDrained,
    CraftTooLong,
    CraftTooWide,
    DeepDraught,
    UnknownChamber,
)
from canal.types import LockageTicket


def flood_chamber(yard, chamber_id):
    """Open paddles, equalize the pound, and seat both mitre gates."""
    spec = yard.lookup(chamber_id)
    if spec is None:
        raise UnknownChamber(chamber_id)
    chamber = Chamber(spec)
    chamber.equalize()
    chamber.seat_gates()
    return chamber


class Chamber:
    def __init__(self, spec):
        self.spec = spec
        self.chamber_id = spec.chamber_id
        self.flooded = False
        self.drained = False
        self.gates_seated = False
        self.water = 0.0
        self.occupants = []
        self.cill_hold = None

    def equalize(self):
        self.flooded = True
        self.drained = False
        self.water = self.spec.rise

    def seat_gates(self):
        if not self.flooded:
            raise ChamberDrained(self.chamber_id)
        self.gates_seated = True

    def accept(self, craft):
        if self.drained or not self.flooded or not self.gates_seated:
            raise ChamberDrained(self.chamber_id)
        if craft.locked:
            raise AlreadyLocked(craft.craft_id)
        if craft.draught > self.spec.depth:
            raise DeepDraught(craft.craft_id)
        if craft.length > self.spec.length:
            raise CraftTooLong(craft.craft_id)
        if craft.beam > self.spec.beam:
            raise CraftTooWide(craft.craft_id)
        craft.locked = True
        self.occupants.append(craft.craft_id)
        return LockageTicket(craft.craft_id, self.chamber_id, self.spec.rise)

    def hold_against_cill(self, craft):
        if craft.craft_id not in self.occupants:
            raise AlreadyLocked(craft.craft_id)
        self.cill_hold = craft.craft_id

    def clear_sill(self):
        self.cill_hold = None

    def drain(self):
        self.drained = True
        self.flooded = False
        self.gates_seated = False
        self.water = 0.0
        self.cill_hold = None
