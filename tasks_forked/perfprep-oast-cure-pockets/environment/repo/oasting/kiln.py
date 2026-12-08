from oasting.types import Reading
from oasting.varieties import target_moisture

_YARD = {}


class Kiln:
    def __init__(self, floor_id):
        self.floor_id = floor_id
        self._lit = False
        self.cowl = "idle"
        self.banked = False
        self.draws = 0

    def kindle(self):
        self._lit = True
        self.cowl = "windward"
        self.banked = False

    def set_cowl(self, facing):
        if not self._lit:
            raise RuntimeError("floor %s is dark" % self.floor_id)
        self.cowl = facing

    def draw(self, pocket):
        if not self._lit:
            raise RuntimeError("floor %s is dark" % self.floor_id)
        target = target_moisture(pocket.variety)
        ended = target if pocket.moisture > target else pocket.moisture
        solids = pocket.green_kg * (1.0 - pocket.moisture)
        dry_kg = solids / (1.0 - ended) if ended < 1.0 else 0.0
        self.draws += 1
        return Reading(
            label=pocket.label,
            variety=pocket.variety,
            moisture=round(ended, 4),
            dry_kg=round(dry_kg, 3),
        )

    def bank(self):
        if not self._lit:
            raise RuntimeError("floor %s is dark" % self.floor_id)
        self.banked = True
        self.cowl = "lee"


def kindle_kiln(floor_id):
    kiln = Kiln(floor_id)
    kiln.kindle()
    return kiln


def open_floor(floor_id):
    return kindle_kiln(floor_id)


def kiln_for(floor_id):
    kiln = _YARD.get(floor_id)
    if kiln is None:
        kiln = kindle_kiln(floor_id)
        _YARD[floor_id] = kiln
    return kiln


def bound_floors():
    return sorted(_YARD)


def unbind(floor_id):
    return _YARD.pop(floor_id, None)
