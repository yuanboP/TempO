from lockbook.passage import Passage
from lockbook.slots import reduce_slots


class Muster:
    """Passages already laid out into pool slots."""

    def __init__(self, passages, key, slots, legend):
        if key not in Passage.field_names():
            raise KeyError(key)
        if len(slots) != len(passages):
            raise ValueError("slot column must align with passages")
        self._passages = list(passages)
        self._key = key
        self._slots = list(slots)
        self._legend = list(legend)

    def __len__(self):
        return len(self._passages)

    def key(self):
        return self._key

    def passages(self):
        return list(self._passages)

    def legend(self):
        return list(self._legend)

    def stamp_at(self, index):
        return self._legend[self._slots[index]]

    def members(self, mark):
        try:
            slot = self._legend.index(mark)
        except ValueError:
            return []
        return [p for p, s in zip(self._passages, self._slots) if s == slot]

    def _values(self, field):
        if field not in Passage.field_names():
            raise KeyError(field)
        return [getattr(p, field) for p in self._passages]

    def total(self, field):
        pooled = reduce_slots(self._slots, self._legend, self._values(field), "total")
        return dict(zip(self._legend, pooled))

    def peak(self, field):
        pooled = reduce_slots(self._slots, self._legend, self._values(field), "peak")
        return dict(zip(self._legend, pooled))

    def count(self):
        tallies = [0] * len(self._legend)
        for slot in self._slots:
            tallies[slot] += 1
        return dict(zip(self._legend, tallies))
