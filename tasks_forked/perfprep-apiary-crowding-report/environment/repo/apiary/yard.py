"""Yards and the hives standing in them."""

from dataclasses import dataclass, field


@dataclass
class Hive:
    tag: str
    queen_code: str
    brood_frames: int = 0
    temper: str = "calm"


@dataclass
class Yard:
    name: str
    hives: list = field(default_factory=list)

    def add(self, hive):
        """Stand a hive in this yard and return it."""
        self.hives.append(hive)
        return hive

    def tags(self):
        """Return the tags of every hive in the yard, in standing order."""
        return [hive.tag for hive in self.hives]

    def hive(self, tag):
        """Return the hive carrying ``tag``, or ``None``."""
        for hive in self.hives:
            if hive.tag == tag:
                return hive
        return None

    def queen_codes(self):
        """Return the queen code of every hive, in standing order."""
        return [hive.queen_code for hive in self.hives]
