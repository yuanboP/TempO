"""The shelved collection."""

from .keys import KeyTable
from .model import sort_by_accession


class Catalogue:
    """Sheets currently on the shelves."""

    def __init__(self, sheets=()):
        self._sheets = list(sheets)

    def __len__(self):
        return len(self._sheets)

    def __iter__(self):
        return iter(self._sheets)

    def add(self, sheet):
        self._sheets.append(sheet)
        return sheet

    def extend(self, sheets):
        for sheet in sheets:
            self.add(sheet)

    def sheets(self):
        return list(self._sheets)

    def accessions(self):
        return [sheet.accession for sheet in self._sheets]

    def shelf_order(self):
        return sort_by_accession(self._sheets)


def dedupe_sheets(sheets):
    """The first sheet of each profile, in the order given."""
    sheets = list(sheets)
    table = KeyTable(sheets)
    seen = set()
    out = []
    for sheet in sheets:
        key = table.key_for(sheet)
        if key in seen:
            continue
        seen.add(key)
        out.append(sheet)
    return out


def group_by_profile(sheets):
    """Sheets bucketed by profile key."""
    sheets = list(sheets)
    table = KeyTable(sheets)
    groups = {}
    for sheet in sheets:
        groups.setdefault(table.key_for(sheet), []).append(sheet)
    return groups


def profile_counts(sheets):
    """How many sheets sit under each profile key."""
    return {key: len(group) for key, group in group_by_profile(sheets).items()}
