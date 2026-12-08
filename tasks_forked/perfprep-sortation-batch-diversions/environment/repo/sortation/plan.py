"""The sort plan: which chute a parcel belongs in."""

from .chutes import Chute


class SortPlan:
    """An ordered set of chutes plus the site's standing diversion rules.

    Chutes are consulted in declaration order, so the narrow masks are
    expected to be declared before the catch-alls.
    """

    def __init__(self, chutes, diversions=()):
        self.chutes = list(chutes)
        self.diversions = list(diversions)
        self._by_code = {}
        for chute in self.chutes:
            if chute.code in self._by_code:
                raise ValueError("duplicate chute code %r" % (chute.code,))
            self._by_code[chute.code] = chute

    def chute(self, code):
        """The chute with this code, or ``None``."""
        return self._by_code.get(code)

    def route(self, parcel):
        """The chute a parcel belongs in, ignoring diversions."""
        for chute in self.chutes:
            if chute.accepts(parcel.destination):
                return chute
        return None

    def load_table(self, parcels):
        """``(counts by chute code, number of unroutable parcels)``."""
        counts = dict((chute.code, 0) for chute in self.chutes)
        spilled = 0
        for parcel in parcels:
            chute = self.route(parcel)
            if chute is None:
                spilled += 1
            else:
                counts[chute.code] += 1
        return counts, spilled

    def over_capacity(self, parcels):
        """Chute codes whose load exceeds their declared capacity."""
        counts, _ = self.load_table(parcels)
        over = []
        for chute in self.chutes:
            if chute.capacity and counts[chute.code] > chute.capacity:
                over.append(chute.code)
        return over

    def add_chute(self, code, mask, capacity=0):
        """Append a chute to the end of the plan."""
        chute = Chute(code, mask, capacity)
        if chute.code in self._by_code:
            raise ValueError("duplicate chute code %r" % (chute.code,))
        self.chutes.append(chute)
        self._by_code[chute.code] = chute
        return chute
