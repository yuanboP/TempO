"""The shop's catalogue of firing profiles."""

from . import curve
from .profiles import parse_profile, STOCK_PROFILES


class UnknownProfile(KeyError):
    pass


class CurveLibrary:
    """Holds the profiles a kiln is allowed to run."""

    def __init__(self, sources=None):
        self._sources = dict(STOCK_PROFILES if sources is None else sources)
        self._profiles = {}
        self._tables = {}

    def names(self):
        return sorted(self._sources)

    def add(self, name, text):
        self._sources[name] = text
        self._profiles.pop(name, None)
        self._tables.pop(name, None)

    def profile(self, name):
        if name not in self._sources:
            raise UnknownProfile(name)
        parsed = self._profiles.get(name)
        if parsed is None:
            parsed = parse_profile(name, self._sources[name])
            self._profiles[name] = parsed
        return parsed

    def table_for(self, name):
        """The minute-by-minute setpoint table for a named profile."""
        table = self._tables.get(name)
        if table is None:
            table = curve.build_ramp(self.profile(name))
            self._tables[name] = table
        return table
