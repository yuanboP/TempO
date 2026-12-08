"""Shed tables.

The shed is the opening the shuttle passes through.  A shed table records, for
every pick of a draft, whether each warp end stands up or lies down.
"""


class ShedTable(object):
    def __init__(self, draft, rows):
        self.draft = draft
        self.rows = tuple(rows)

    def row(self, pick):
        return self.rows[pick]

    def column(self, end):
        return tuple(row[end] for row in self.rows)

    def raised_count(self, pick):
        return sum(self.rows[pick])

    def __len__(self):
        return len(self.rows)

    def __iter__(self):
        return iter(self.rows)


def build_table(draft):
    threading = draft.threading
    rows = []
    for treadle in draft.treadling:
        lifted = draft.tieup[treadle]
        row = []
        for shaft in threading:
            up = 0
            for tied in lifted:
                if tied == shaft:
                    up = 1
                    break
            row.append(up)
        rows.append(tuple(row))
    return ShedTable(draft, rows)


_TABLES = {}


def table_for(draft):
    key = draft.fingerprint()
    table = _TABLES.get(key)
    if table is None:
        table = build_table(draft)
        _TABLES[key] = table
    return table


def clear_tables():
    _TABLES.clear()
