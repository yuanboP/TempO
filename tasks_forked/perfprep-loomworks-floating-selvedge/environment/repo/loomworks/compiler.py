"""Turns a draft's threading and tie-up into a shed for every treadle."""


class ShedProgram:
    """The lifted/sunk state of every warp end, one row per treadle."""

    __slots__ = ("ends", "rows")

    def __init__(self, ends, rows):
        self.ends = ends
        self.rows = rows

    def row(self, treadle):
        if treadle < 0 or treadle >= len(self.rows):
            raise ValueError("treadle %r is not tied up" % (treadle,))
        return self.rows[treadle]

    def __len__(self):
        return len(self.rows)

    def __repr__(self):
        return "<ShedProgram %d treadles x %d ends>" % (len(self.rows), self.ends)


def compile_shed(draft):
    """Resolve the tie-up against the threading, end by end."""
    threading = draft.threading
    rows = []
    for lifted in draft.tie_up:
        row = []
        for shaft in threading:
            row.append(shaft in lifted)
        rows.append(tuple(row))
    return ShedProgram(len(threading), tuple(rows))
