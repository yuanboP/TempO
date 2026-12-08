"""Addressing the frames of a hive body by tag rather than by slot."""

from .frames import sort_by_slot


def build_tag_index(frames):
    """Map every tag in ``frames`` to the frame carrying it.

    Duplicate tags are a bookkeeping error upstream; the lowest slot wins so
    that the result is stable no matter how the sheet was typed up.
    """
    index = {}
    for frame in sort_by_slot(frames):
        index.setdefault(frame.tag, frame)
    return index


class Placement:
    """A hive body's frames, addressable by tag."""

    def __init__(self, frames):
        self._frames = tuple(frames)
        self._index = None

    def __len__(self):
        return len(self._frames)

    def __iter__(self):
        return iter(self._frames)

    def index(self):
        if self._index is None:
            self._index = build_tag_index(self._frames)
        return self._index

    def find(self, tag):
        """The frame carrying ``tag``, or ``None``."""
        return self.index().get(tag)

    def holds(self, tag):
        return tag in self.index()

    def slot_of(self, tag):
        frame = self.find(tag)
        return None if frame is None else frame.slot

    def occupied_slots(self):
        return sorted(f.slot for f in self._frames)


def frame_at_tag(frames, tag):
    """The frame carrying ``tag`` inside ``frames``, or ``None``."""
    return Placement(frames).find(tag)


def free_slots(frames, capacity):
    """Slots below ``capacity`` that nothing is standing in."""
    taken = set(Placement(frames).occupied_slots())
    return [s for s in range(capacity) if s not in taken]
