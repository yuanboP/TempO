"""Take a filed slip and bind it as kiln intake for the rest of the house."""

from oast.cards import card_from
from oast.slip import _fields_of, file_slip


class Intake:
    def __init__(self, sheet):
        self.sheet = sheet
        self.fields = _fields_of(sheet)

    @property
    def lot(self):
        return self.sheet["lot"]

    @property
    def variety(self):
        return self.sheet["variety"]

    @property
    def floors(self):
        return list(self.sheet["floors"])

    @property
    def finish_floor(self):
        return self.sheet["finish_floor"]

    def spread(self, bay):
        """Lay the lot onto one painted kiln bay."""
        if bay.floor not in self.sheet["floors"]:
            raise ValueError(
                "lot %s is not booked on floor %s" % (self.lot, bay.floor)
            )
        depth = _hair_depth(self.sheet["hair"], bay.span)
        return {
            "lot": self.lot,
            "variety": self.variety,
            "floor": bay.floor,
            "span": bay.span,
            "hair": self.sheet["hair"],
            "depth": depth,
            "cure": self.sheet["cure"],
        }

    def draught_at(self, hour):
        """Cowl setting the dryer uses at a given hour of the cure."""
        base = _draught_bias(self.sheet["draught"])
        moisture = self.sheet["moisture_in"]
        # Early hours hold a closer cowl while the green cone is still
        # throwing water; later hours open toward the booked draught.
        if hour < 4:
            point = "close"
            bias = base - 2
        elif hour < 8:
            point = "mid"
            bias = base
        else:
            point = self.sheet["draught"]
            bias = base + 1
        if moisture >= 80:
            bias += 1
        return {
            "lot": self.lot,
            "hour": hour,
            "cowl_point": point,
            "bias": bias,
            "sulphur": self.sheet["sulphur"],
        }

    def pocket_tally(self):
        """How the dried lot is sewn into pockets."""
        weight = self.sheet["pocket"]
        if weight <= 0:
            raise ValueError("lot %s has no pocket weight" % self.lot)
        # A pale cure sheds a little more than a deep one; the house
        # still sews to the booked pocket mark and notes the leftover.
        shed = 0.08 if self.sheet["cure"] == "pale" else 0.05
        leftover = round(weight * shed, 2)
        return {
            "lot": self.lot,
            "variety": self.variety,
            "pocket": weight,
            "leftover": leftover,
            "notes": list(self.sheet["notes"]),
        }

    def card_at(self, station):
        return card_from(self.fields, station)


def take_in(text, house="main"):
    return Intake(file_slip(text, house=house))


def _hair_depth(hair, span):
    base = 14 if "open" in hair else 11
    return base + span // 8


def _draught_bias(name):
    return {"close": 1, "mid": 3, "open": 5}.get(name, 3)
