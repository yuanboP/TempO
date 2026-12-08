"""Physical chutes on the sorter."""

from .masks import compile_mask


class Chute:
    """One chute, and the destinations it takes."""

    __slots__ = ("code", "mask", "capacity", "matcher")

    def __init__(self, code, mask, capacity=0):
        self.code = code
        self.mask = mask
        self.capacity = int(capacity)
        self.matcher = compile_mask(mask)

    def accepts(self, destination):
        """True when a parcel for ``destination`` may be dropped here."""
        return self.matcher.test(destination)

    def __repr__(self):
        return "Chute(%r, %r, capacity=%d)" % (self.code, self.mask, self.capacity)
