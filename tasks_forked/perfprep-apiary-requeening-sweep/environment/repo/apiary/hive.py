"""Hives and the yards they stand in."""

from dataclasses import dataclass, field


@dataclass
class Hive:
    """One colony on one stand."""

    hive_id: str
    yard: str
    queen_age_seasons: int = 0
    temperament: str = "calm"
    frames: int = 10
    marked: bool = True

    def needs_requeening(self):
        """True when the queen is past her third season or the bees run hot."""
        return self.queen_age_seasons >= 3 or self.temperament == "hot"


@dataclass
class Apiary:
    """A named collection of hives, possibly spread over several yards."""

    name: str
    hives: list = field(default_factory=list)

    def add(self, hive):
        self.hives.append(hive)
        return hive

    def in_yard(self, yard):
        return [h for h in self.hives if h.yard == yard]

    def yards(self):
        seen = []
        for hive in self.hives:
            if hive.yard not in seen:
                seen.append(hive.yard)
        return seen

    def __iter__(self):
        return iter(self.hives)

    def __len__(self):
        return len(self.hives)
