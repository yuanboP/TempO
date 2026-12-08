"""A press shift holds the stand book opened at first bell."""

from __future__ import annotations

from corkmill.forest import FlotationTable, pull_flotation_table


class PressShift:
    def __init__(self, stand_ids):
        self.stand_ids = list(stand_ids)
        self.book = {sid: pull_flotation_table(sid) for sid in self.stand_ids}

    def table_for(self, stand_id: str) -> FlotationTable:
        try:
            return self.book[stand_id]
        except KeyError:
            raise KeyError("stand %r is not on this press" % (stand_id,)) from None
