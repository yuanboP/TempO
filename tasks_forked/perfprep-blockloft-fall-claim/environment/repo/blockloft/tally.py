"""Day-book of falls accepted against hung purchases."""

from __future__ import annotations


class TallyRefused(ValueError):
    def __init__(self, tag, fall):
        self.tag = tag
        self.fall = fall
        ValueError.__init__(self, "tally refused %r on %r" % (fall, tag))


class TallyRow:
    def __init__(self, tag, fall, binds):
        self.tag = tag
        self.fall = fall
        self.binds = binds


class TallyBook:
    def __init__(self, loft):
        self.loft = loft
        self.rows = []

    def record(self, tag, fall):
        purchase = self.loft.purchase(tag)
        binds = purchase.reeve.match(fall)
        if binds is None:
            raise TallyRefused(tag, fall)
        row = TallyRow(tag, fall, dict(binds))
        self.rows.append(row)
        return row

    def for_tag(self, tag):
        return [row for row in self.rows if row.tag == tag]
