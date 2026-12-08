
"""The terminal."""

KINDS = ("ferry", "foot-ferry", "freight", "tug", "service")


class UnknownKind(ValueError):
    """Raised for a vessel kind the terminal does not berth."""


class Movement:
    """One recorded movement."""

    def __init__(self, at, vessel, kind, direction, passengers, tonnes):
        self.at = at
        self.vessel = vessel
        self.kind = kind
        self.direction = direction
        self.passengers = passengers
        self.tonnes = tonnes

    def __repr__(self):
        return f"Movement({self.at}, {self.vessel!r}, {self.direction})"


class Terminal:
    """Movements, with the totals accumulated as they are recorded."""

    def __init__(self):
        self.journal = []
        self.totals = {kind: {"in_sailings": 0, "in_passengers": 0,
                              "out_sailings": 0, "out_passengers": 0}
                       for kind in KINDS}
        self.berthed = {}

    def record(self, movement):
        """Record a movement and roll it into the totals."""
        if movement.kind not in self.totals:
            raise UnknownKind(movement.kind)
        self.journal.append(movement)
        bucket = self.totals[movement.kind]
        if movement.direction == "in":
            bucket["in_sailings"] += 1
            bucket["in_passengers"] += movement.passengers
            self.berthed[movement.vessel] = movement.at
        else:
            bucket["out_sailings"] += 1
            bucket["out_passengers"] += movement.passengers
            self.berthed.pop(movement.vessel, None)
        return movement

    def walk(self):
        """Every recorded movement, in the order it happened."""
        for movement in self.journal:
            yield movement

    def totals_for(self, kind):
        """The totals accumulated for one kind of vessel."""
        try:
            return dict(self.totals[kind])
        except KeyError:
            raise UnknownKind(kind) from None

    def alongside(self):
        return list(self.berthed)

    def __len__(self):
        return len(self.journal)
