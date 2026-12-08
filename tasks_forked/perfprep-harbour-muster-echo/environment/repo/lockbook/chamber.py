from lockbook.marks import bin_passages, echo_passages
from lockbook.muster import Muster
from lockbook.passage import Passage


class ChamberLog:
    """Ordered record of vessels that have cleared a lock."""

    def __init__(self, passages=None):
        self._passages = list(passages or [])

    def add(self, passage):
        if not isinstance(passage, Passage):
            raise TypeError("expected a Passage")
        self._passages.append(passage)

    def __len__(self):
        return len(self._passages)

    def passages(self):
        return list(self._passages)

    def muster(self, key):
        names = [getattr(p, key) for p in self._passages]
        slots, legend = bin_passages(names)
        return Muster(self._passages, key, slots, legend)

    def echo(self, key, field, op="total"):
        return echo_passages(self._passages, key, field, op)
