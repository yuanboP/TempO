"""A yard is the set of hives one beekeeper walks."""

from .matching import find_frame, frame_lookup
from .models import Hive


class Yard:
    def __init__(self, hives=None):
        self._hives = {}
        for hive in hives or []:
            self.add(hive)

    def add(self, hive):
        self._hives[hive.code] = hive
        return hive

    def hive(self, code):
        return self._hives.get(code)

    def codes(self):
        return sorted(self._hives)

    def locate(self, code, tag):
        """Where a single frame sits in one hive, or None."""
        hive = self.hive(code)
        if hive is None:
            return None
        return find_frame(hive, tag)

    def census(self):
        """How many distinct frames each hive can answer for."""
        counts = {}
        for code, hive in self._hives.items():
            table = frame_lookup(hive)
            counts[code] = len({id(frame) for frame in table.values()})
        return counts

    def build(self, code, frames=()):
        return self.add(Hive(code, list(frames)))
