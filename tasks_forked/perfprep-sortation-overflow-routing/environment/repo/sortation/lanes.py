"""Belt lanes on the sortation floor."""

from .masks import compile_mask

__all__ = ["Lane"]


class Lane:
    """One physical lane, keyed by the codes it is set up to take."""

    def __init__(self, lane_id, pattern, capacity, in_service=True):
        self.id = lane_id
        self.pattern = pattern
        self.capacity = int(capacity)
        self.in_service = bool(in_service)
        self.mask = compile_mask(pattern)

    def accepts(self, code):
        """True when this lane is open and set up for ``code``."""
        return self.in_service and self.mask.test(code)

    def __repr__(self):
        return "Lane(%r, %r, capacity=%d)" % (self.id, self.pattern, self.capacity)
