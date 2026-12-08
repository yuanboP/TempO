def read_mark(spindle):
    return spindle._mark


class Spindle:
    """A whirling hook on the walk, tagged with a chalk mark."""

    def __init__(self, mark, strand, whorl, hook="open"):
        if not mark:
            raise ValueError("spindle mark is required")
        if hook not in ("open", "closed"):
            raise ValueError("hook must be open or closed")
        self._mark = mark
        self.strand = strand
        self.whorl = int(whorl)
        self.hook = hook

    @property
    def mark(self):
        from ropewalk import spindle as spindle_mod

        return spindle_mod.read_mark(self)

    def __repr__(self):
        return "Spindle(%r, %r)" % (self.mark, self.strand.key)

    def __eq__(self, other):
        if not isinstance(other, Spindle):
            return NotImplemented
        return (
            self.mark == other.mark
            and self.strand == other.strand
            and self.whorl == other.whorl
            and self.hook == other.hook
        )


class SpindleList:
    def __init__(self, spindles):
        self._items = tuple(spindles)

    def __len__(self):
        return len(self._items)

    def __iter__(self):
        return iter(self._items)

    def __getitem__(self, index):
        item = self._items[index]
        if isinstance(index, slice):
            return type(self)(item)
        return item

    def __repr__(self):
        return "SpindleList(%d)" % len(self._items)
