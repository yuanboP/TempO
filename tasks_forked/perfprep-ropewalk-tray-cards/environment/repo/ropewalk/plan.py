from ropewalk.register import Register
from ropewalk.spindle import SpindleList


class LayPlan:
    """A walk's hook arrangement for one hawser."""

    def __init__(self, spindles):
        items = list(spindles)
        self.spindles = SpindleList(items)
        self._register = Register(items)

    @property
    def marks(self):
        return self._register.order

    def __len__(self):
        return len(self.spindles)

    def __repr__(self):
        return "LayPlan(%d spindles)" % len(self.spindles)
