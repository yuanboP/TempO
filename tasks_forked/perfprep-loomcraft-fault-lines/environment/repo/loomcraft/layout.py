"""Physical description of a loom telemetry frame."""


UNIT_ALIASES = {
    "": "",
    "mm": "mm",
    "millimetre": "mm",
    "millimeter": "mm",
    "m": "m",
    "metre": "m",
    "meter": "m",
    "n": "N",
    "newton": "N",
    "newtons": "N",
    "c": "degC",
    "celsius": "degC",
    "degc": "degC",
    "rpm": "rpm",
    "revs/min": "rpm",
    "pct": "%",
    "percent": "%",
    "%": "%",
    "mpm": "m/min",
    "m/min": "m/min",
    "metres/min": "m/min",
}


class BadUnit(ValueError):
    """Raised when a slot declares a unit the mill does not know."""


def canonical_unit(raw):
    """Fold a written-down unit onto the mill's canonical spelling."""
    text = (raw or "").strip().lower()
    text = text.replace(" per ", "/").replace(" ", "")
    if text.endswith("s") and text[:-1] in UNIT_ALIASES:
        text = text[:-1]
    if text not in UNIT_ALIASES:
        raise BadUnit(raw)
    return UNIT_ALIASES[text]


class Slot(object):
    """One measured quantity in a frame."""

    __slots__ = ("label", "unit", "offset", "scale")

    def __init__(self, label, unit, offset, scale=1.0):
        self.label = label
        self.unit = unit
        self.offset = offset
        self.scale = scale

    def __repr__(self):
        return "Slot(%r, offset=%d)" % (self.label, self.offset)


class SlotLayout(object):
    """The ordered slots a given loom writes into every frame."""

    def __init__(self, name, slots):
        self.name = name
        self._slots = tuple(slots)

    def __iter__(self):
        return iter(self._slots)

    def __len__(self):
        return len(self._slots)

    def ordered(self):
        return tuple(sorted(self._slots, key=lambda slot: slot.offset))

    def width(self):
        return max([slot.offset for slot in self._slots]) + 1
