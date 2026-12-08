
"""Signalboxes and the berths they hold."""


class UnknownTrack(KeyError):
    """Raised for a track code the box does not hold."""


class Berth:
    """One berth on the panel."""

    def __init__(self, code, description, aspect="red", length=0):
        self.code = code
        self.description = description
        self.aspect = aspect
        self.length = length

    def __repr__(self):
        return f"Berth({self.code!r}, {self.aspect!r})"


class Signalbox:
    """Berths in commissioning order, keyed by track code when commissioned."""

    def __init__(self, berths):
        self.commissioned = list(berths)
        self._by_code = {}
        for berth in self.commissioned:
            self._by_code.setdefault(berth.code, berth)

    def order(self):
        """The berths, in the order they were commissioned."""
        for berth in self.commissioned:
            yield berth

    def on(self, code):
        """The berth held under a track code."""
        try:
            return self._by_code[code]
        except KeyError:
            raise UnknownTrack(code) from None

    def holds(self, code):
        return code in self._by_code

    def codes(self):
        return [b.code for b in self.commissioned]

    def __len__(self):
        return len(self.commissioned)
