"""Jobs and the sheets that make them up."""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class Sheet:
    """One press sheet: which profile it runs on and which cells carry ink."""

    name: str
    profile: str
    cells: Tuple[Tuple[int, int], ...]
    fold_row: int = 0


@dataclass(frozen=True)
class Job:
    ticket: str
    sheets: Tuple[Sheet, ...] = ()

    def profiles_used(self):
        seen = []
        for sheet in self.sheets:
            if sheet.profile not in seen:
                seen.append(sheet.profile)
        return seen

    def sheet(self, name):
        for candidate in self.sheets:
            if candidate.name == name:
                return candidate
        raise KeyError(name)


def build_job(ticket, rows):
    """Build a job from ``(name, profile, cells, fold_row)`` rows."""
    sheets = []
    for row in rows:
        name, prof, cells = row[0], row[1], tuple(tuple(c) for c in row[2])
        fold_row = row[3] if len(row) > 3 else 0
        sheets.append(Sheet(name, prof, cells, fold_row))
    return Job(ticket, tuple(sheets))
