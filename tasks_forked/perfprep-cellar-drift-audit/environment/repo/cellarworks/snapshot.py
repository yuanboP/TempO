"""A settled view of the cellar taken at one moment in time."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    strength: float
    residue: float
    oak_index: int


class CaskSnapshot:
    """Immutable view over cask records as they stood at sweep time."""

    def __init__(self, records):
        self._records = dict(records)

    def __len__(self):
        return len(self._records)

    def __contains__(self, code):
        return code in self._records

    def codes(self):
        return sorted(self._records)

    def profile(self, code):
        record = self._records.get(code)
        if record is None:
            return None
        return Profile(record.strength, record.residue, record.oak_index)

    def curve(self, code):
        record = self._records.get(code)
        if record is None:
            return []
        return list(record.curve)

    def cooperage(self, code):
        record = self._records.get(code)
        if record is None:
            return None
        return record.cooperage

    def fill_year(self, code):
        record = self._records.get(code)
        if record is None:
            return None
        return record.fill_year
