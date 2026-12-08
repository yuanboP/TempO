"""Exceptions raised while reading specimen sheets."""


class HerbariumError(Exception):
    """Base class for every error this package raises."""


class UnknownCaption(HerbariumError):
    """A caption on a sheet does not name any slot in the schema."""

    def __init__(self, caption):
        super().__init__("no slot is captioned %r" % (caption,))
        self.caption = caption


class CaptionClash(HerbariumError):
    """Two slots in a schema claim the same caption."""

    def __init__(self, caption, first, second):
        super().__init__(
            "caption %r is claimed by both %r and %r" % (caption, first, second)
        )
        self.caption = caption
        self.first = first
        self.second = second


class SheetConflict(HerbariumError):
    """One sheet supplied a slot twice."""

    def __init__(self, key):
        super().__init__("slot %r was written twice on one sheet" % (key,))
        self.key = key


class CellRejected(HerbariumError):
    """A cell's text does not fit the shape its slot expects."""

    def __init__(self, key, raw):
        super().__init__("slot %r cannot hold %r" % (key, raw))
        self.key = key
        self.raw = raw
