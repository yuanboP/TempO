"""Bottles, racks and the rack set that holds them."""


class Bottle:
    """A single bottle sitting in a rack."""

    __slots__ = ("code", "vintage", "varietal", "volume_ml")

    def __init__(self, code, vintage, varietal, volume_ml=750):
        self.code = code
        self.vintage = int(vintage)
        self.varietal = varietal
        self.volume_ml = int(volume_ml)

    def seal_token(self):
        """The bottle's contribution to a rolling seal."""
        state = 2166136261
        payload = "%s|%d|%s|%d" % (
            self.code,
            self.vintage,
            self.varietal,
            self.volume_ml,
        )
        for ch in payload:
            state = ((state ^ ord(ch)) * 16777619) & 0xFFFFFFFF
        return state

    def describe(self):
        return "%s %d %s" % (self.code, self.vintage, self.varietal)

    def __repr__(self):
        return "Bottle(%r, %d, %r)" % (self.code, self.vintage, self.varietal)


class Rack:
    """An ordered run of bottles under one rack identifier.

    ``revision`` moves whenever the contents move, so anything keyed on a rack
    is keyed on ``(rack_id, revision)``.
    """

    def __init__(self, rack_id, bottles=None, aisle="A"):
        self.rack_id = rack_id
        self.aisle = aisle
        self.bottles = list(bottles or ())
        self.revision = 0

    def add(self, bottle):
        self.bottles.append(bottle)
        self.revision += 1

    def remove(self, code):
        for index, bottle in enumerate(self.bottles):
            if bottle.code == code:
                del self.bottles[index]
                self.revision += 1
                return True
        return False

    def codes(self):
        return [b.code for b in self.bottles]

    def position_of(self, code):
        for index, bottle in enumerate(self.bottles, 1):
            if bottle.code == code:
                return index
        return None

    def __len__(self):
        return len(self.bottles)

    def __repr__(self):
        return "Rack(%r, %d bottles)" % (self.rack_id, len(self.bottles))


class RackSet:
    """Every rack in the cellar, in walking order."""

    def __init__(self, racks=None):
        self._racks = {}
        self._order = []
        for rack in racks or ():
            self.attach(rack)

    def attach(self, rack):
        if rack.rack_id in self._racks:
            raise ValueError("duplicate rack %r" % (rack.rack_id,))
        self._racks[rack.rack_id] = rack
        self._order.append(rack.rack_id)
        return rack

    def rack(self, rack_id):
        try:
            return self._racks[rack_id]
        except KeyError:
            raise KeyError("no such rack: %r" % (rack_id,))

    def has_rack(self, rack_id):
        return rack_id in self._racks

    def in_order(self):
        return [self._racks[rid] for rid in self._order]

    def rack_ids(self):
        return list(self._order)

    def bottle_count(self):
        return sum(len(r.bottles) for r in self._racks.values())

    def __len__(self):
        return len(self._order)
