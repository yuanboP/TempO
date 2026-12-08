"""Survey documents: what a surveyor walked, before the register is consulted."""


class Hold:
    """A registered hold against a parcel, in whole cents."""

    __slots__ = ("kind", "amount")

    def __init__(self, kind, amount):
        self.kind = kind
        self.amount = int(amount)

    def __repr__(self):
        return "Hold(%r, %d)" % (self.kind, self.amount)


class SurveyEntry:
    __slots__ = ("code", "withdrawn", "holds")

    def __init__(self, code, withdrawn=False, holds=None):
        self.code = code
        self.withdrawn = bool(withdrawn)
        self.holds = list(holds or [])

    def __repr__(self):
        return "SurveyEntry(%r, withdrawn=%r, holds=%r)" % (
            self.code,
            self.withdrawn,
            self.holds,
        )


class Survey:
    def __init__(self, reference, entries):
        self.reference = reference
        self.entries = list(entries)

    def codes(self):
        return [entry.code for entry in self.entries]

    def standing(self):
        """Entries the surveyor did not withdraw, in document order."""
        return [entry for entry in self.entries if not entry.withdrawn]

    def __len__(self):
        return len(self.entries)
