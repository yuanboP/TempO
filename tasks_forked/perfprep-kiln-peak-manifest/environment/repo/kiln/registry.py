"""The registry a controller session holds while it plans firings."""

from . import library


class ProfileRegistry:
    """Hands out compiled profiles for a planning session."""

    def __init__(self, names=None):
        self._compiled = {}
        for name in names or ():
            self.curve(name)

    def known(self, name):
        return name in library.RAW_PROFILES

    def curve(self, name):
        compiled = self._compiled.get(name)
        if compiled is None:
            compiled = library.compile_profile(name)
            self._compiled[name] = compiled
        return compiled

    def total_minutes(self, name):
        return self.curve(name).total_minutes

    def loaded(self):
        return sorted(self._compiled)

    def drop(self, name):
        self._compiled.pop(name, None)
