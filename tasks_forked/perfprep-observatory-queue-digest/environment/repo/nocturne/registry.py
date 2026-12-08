"""Compiled instrument profiles, handed out for the length of a run."""

from . import catalog


class ProfileRegistry:
    """Serves compiled profiles to everything working on one night's queue."""

    def __init__(self):
        self._compiled = {}

    def profile(self, key):
        profile = self._compiled.get(key)
        if profile is None:
            profile = catalog.compile_profile(key)
            self._compiled[key] = profile
        return profile

    def bands(self, key):
        return self.profile(key)["bands"]

    def limits(self, key):
        return self.profile(key)["limits"]

    def touched(self):
        return sorted(self._compiled)


def profile_for(key):
    """The compiled profile for one instrument."""
    return ProfileRegistry().profile(key)


def limits_for(key):
    """The operating limits for one instrument."""
    return profile_for(key)["limits"]
