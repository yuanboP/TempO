"""Post-flight trim applied to selected channels of a stream."""

from .layout import UnknownChannel


class TrimTable:
    """A per-channel additive trim, resolved against one layout."""

    def __init__(self, layout, trims):
        self.layout = layout
        index = layout.slot_index()
        self._by_slot = {}
        for name, delta in trims.items():
            if name not in index:
                raise UnknownChannel(name)
            self._by_slot[index[name]] = delta

    def apply(self, frame):
        out = list(frame)
        for slot, delta in self._by_slot.items():
            out[slot] = out[slot] + delta
        return tuple(out)

    def apply_all(self, frames):
        return [self.apply(frame) for frame in frames]


def drift(layout, frames, name):
    """Raw drift of one channel across a capture."""
    index = layout.slot_index()
    if name not in index:
        raise UnknownChannel(name)
    slot = index[name]
    values = [frame[slot] for frame in frames]
    if not values:
        return 0
    return values[-1] - values[0]
