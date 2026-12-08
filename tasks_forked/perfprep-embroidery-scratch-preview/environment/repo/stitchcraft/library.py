"""A named collection of pattern sources."""

from .compiler import compile_source
from .errors import PatternError


class PatternLibrary:
    """Holds pattern source under a name and hands out programs."""

    def __init__(self, sources=None):
        self._sources = {}
        self._programs = {}
        for name, source in (sources or {}).items():
            self.register(name, source)

    def register(self, name, source):
        self._sources[name] = source
        self._programs.pop(name, None)

    def drop(self, name):
        self._sources.pop(name, None)
        self._programs.pop(name, None)

    def names(self):
        return sorted(self._sources)

    def source(self, name):
        try:
            return self._sources[name]
        except KeyError:
            raise PatternError("no pattern named %r" % (name,))

    def program(self, name):
        program = self._programs.get(name)
        if program is None:
            program = compile_source(self.source(name))
            self._programs[name] = program
        return program
