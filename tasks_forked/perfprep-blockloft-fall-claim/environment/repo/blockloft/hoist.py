"""Putting a fall onto a hung purchase."""

from __future__ import annotations


class HoistRefused(ValueError):
    def __init__(self, tag, fall):
        self.tag = tag
        self.fall = fall
        ValueError.__init__(self, "purchase %r refused fall %r" % (tag, fall))


class HoistTicket:
    def __init__(self, tag, fall, binds):
        self.tag = tag
        self.fall = fall
        self.binds = binds

    def __repr__(self):
        return "HoistTicket(%r, %r, %r)" % (self.tag, self.fall, self.binds)


def hoist_fall(purchase, fall):
    binds = purchase.reeve.match(fall)
    if binds is None:
        raise HoistRefused(purchase.tag, fall)
    return HoistTicket(purchase.tag, fall, dict(binds))
