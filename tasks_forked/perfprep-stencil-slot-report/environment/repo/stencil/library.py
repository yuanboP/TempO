"""Where plate sources live before anyone asks for them."""


class UnknownPlate(KeyError):
    """Raised when a plate name is not in the library."""

    def __str__(self):
        return "no plate named %r" % (self.args[0],)


class Library:
    """A name -> plate source mapping."""

    def __init__(self, sources=None):
        self._sources = {}
        for name, source in (sources or {}).items():
            self.add(name, source)

    def add(self, name, source):
        if not isinstance(name, str) or not name:
            raise ValueError("plate name must be a non-empty string")
        self._sources[name] = source
        return self

    def source(self, name):
        try:
            return self._sources[name]
        except KeyError:
            raise UnknownPlate(name) from None

    def has(self, name):
        return name in self._sources

    def names(self):
        return sorted(self._sources)

    def __len__(self):
        return len(self._sources)
