"""The chase: a frame of locked-up sorts ready for the press."""

from .keys import fold


class Sort(object):
    """One piece of furniture or type locked into a chase."""

    __slots__ = ("key", "body", "pressure", "wear")

    def __init__(self, key, body, pressure=0.0, wear=0):
        self.key = key
        self.body = body
        self.pressure = float(pressure)
        self.wear = int(wear)

    def replaced(self, **changes):
        fields = {
            "key": self.key,
            "body": self.body,
            "pressure": self.pressure,
            "wear": self.wear,
        }
        fields.update(changes)
        return Sort(**fields)

    def __eq__(self, other):
        if not isinstance(other, Sort):
            return NotImplemented
        return (self.key, self.body, self.pressure, self.wear) == (
            other.key,
            other.body,
            other.pressure,
            other.wear,
        )

    def __repr__(self):
        return "Sort(%r, %r, pressure=%.3f, wear=%d)" % (
            self.key,
            self.body,
            self.pressure,
            self.wear,
        )


class Chase(object):
    """An ordered frame of sorts, addressable by folded key."""

    def __init__(self, name, sorts=()):
        self.name = name
        self.sorts = list(sorts)
        self._index = None

    def index(self):
        if self._index is None:
            self._index = dict((fold(s.key), s) for s in self.sorts)
        return self._index

    def add(self, sort):
        self.sorts.append(sort)
        self._index = None

    def drop(self, sort):
        self.sorts.remove(sort)
        self._index = None

    def keys(self):
        return list(self.index())

    def __len__(self):
        return len(self.sorts)

    def __iter__(self):
        return iter(self.sorts)

    def __repr__(self):
        return "Chase(%r, %d sorts)" % (self.name, len(self.sorts))
