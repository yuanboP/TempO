"""Driving a dressed loom through a draft."""

from . import shed


class Loom(object):
    def __init__(self, draft):
        self.draft = draft
        self.position = 0

    def shed_at(self, pick):
        table = shed.table_for(self.draft)
        return table.row(pick % len(table))

    def advance(self):
        self.position = (self.position + 1) % self.draft.picks
        return self.position

    def throw(self, count):
        table = shed.table_for(self.draft)
        thrown = []
        for _ in range(count):
            thrown.append(table.row(self.position))
            self.advance()
        return thrown

    def treadle_order(self):
        return tuple(self.draft.treadling)

    def rest(self):
        self.position = 0
