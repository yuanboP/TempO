
"""The yard."""


class NoVat(LookupError):
    """Raised when no vat takes a mark."""


class Vat:
    """One vat, with the marks it takes."""

    def __init__(self, name, prefixes, capacity=500):
        self.name = name
        self.prefixes = list(prefixes)
        self.capacity = capacity
        self.charged = []

    def takes(self, mark):
        return any(mark.startswith(p) for p in self.prefixes)

    def charge(self, hides):
        """Put a batch of hides through this vat."""
        hides = list(hides)
        self.charged.extend(hides)
        return len(hides)

    def depth(self):
        return len(self.charged)


class Yard:
    """Vats, and the registers that say which vat takes a mark."""

    def __init__(self, vats=None):
        self.vats = list(vats or [])

    def registers(self):
        """Every vat, in the order the yard walks them."""
        for vat in self.vats:
            yield vat

    def resolve(self, mark):
        """The vat that takes a mark. Walks the registers."""
        best = None
        for vat in self.registers():
            if vat.takes(mark):
                if best is None or len(max(vat.prefixes, key=len)) > len(max(best.prefixes, key=len)):
                    best = vat
        if best is None:
            raise NoVat(mark)
        return best

    def names(self):
        return [v.name for v in self.vats]
