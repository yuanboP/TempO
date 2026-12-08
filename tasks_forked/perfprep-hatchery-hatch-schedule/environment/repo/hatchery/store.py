"""Backing store for breed specification sheets.

The sheets arrive as one packed text block per hatchery site.  A site's block
is decoded in full; individual records are not addressable inside it.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ProfileRecord:
    breed: str
    incubation_days: int
    tolerance_days: int
    shell: str
    frame: str


SITE_SHEET = """
# breed | incubation | tolerance | shell | frame
orpington    | 21 | 2 | brown | heavy
sussex       | 21 | 1 | cream | light
leghorn      | 20 | 1 | white | light
marans       | 22 | 2 | dark  | heavy
araucana     | 21 | 2 | blue  | light
wyandotte    | 21 | 1 | brown | heavy
faverolles   | 22 | 3 | cream | heavy
hamburg      | 20 | 1 | white | light
dorking      | 21 | 2 | cream | heavy
campine      | 20 | 2 | white | light
houdan       | 21 | 1 | white | light
crevecoeur   | 22 | 2 | cream | heavy
"""


def _split_row(row):
    return [cell.strip() for cell in row.split("|")]


def _decode_row(row):
    cells = _split_row(row)
    if len(cells) != 5:
        raise ValueError("malformed specification row: %r" % (row,))
    breed, incubation, tolerance, shell, frame = cells
    if not breed:
        raise ValueError("specification row with no breed")
    return ProfileRecord(
        breed=breed,
        incubation_days=int(incubation),
        tolerance_days=int(tolerance),
        shell=shell,
        frame=frame,
    )


class SpecStore:
    """Holds the packed specification sheet for one hatchery site."""

    def __init__(self, sheet=None):
        self._sheet = SITE_SHEET if sheet is None else sheet

    def load_profiles(self):
        """Decode the site sheet and return every breed record it holds."""
        records = []
        seen = set()
        for row in self._sheet.splitlines():
            row = row.strip()
            if not row or row.startswith("#"):
                continue
            record = _decode_row(row)
            if record.breed in seen:
                raise ValueError("duplicate breed in sheet: %s" % record.breed)
            seen.add(record.breed)
            records.append(record)
        if not records:
            raise ValueError("site sheet holds no specification rows")
        return records
