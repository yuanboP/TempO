"""Where named duty schedules live."""

from . import schedules


class UnknownSchedule(KeyError):
    """Raised when a schedule name is not registered."""

    def __str__(self):
        return "no schedule registered as %r" % (self.args[0],)


class Registry(object):
    def __init__(self, sources=None):
        self._sources = dict(sources or {})

    @classmethod
    def builtin(cls):
        return cls(schedules.BUILTIN)

    def add(self, name, source):
        self._sources[name] = source
        return name

    def remove(self, name):
        if name not in self._sources:
            raise UnknownSchedule(name)
        del self._sources[name]

    def source_for(self, name):
        try:
            return self._sources[name]
        except KeyError:
            raise UnknownSchedule(name)

    def names(self):
        return sorted(self._sources)

    def __contains__(self, name):
        return name in self._sources

    def __len__(self):
        return len(self._sources)
