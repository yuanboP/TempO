
"""The balancer."""

from .weights import Backend, cumulative, resolve


class NoBackends(RuntimeError):
    """Raised when a selection is attempted with nothing to select from."""


class Balancer:
    """Backends, and the table draws are resolved against."""

    def __init__(self):
        self.backends = []
        self.table = cumulative([])
        self.cursor = 0

    def add(self, name, weight=1):
        self.backends.append(Backend(name, weight))
        self.table = cumulative(self.backends)
        return self.backends[-1]

    def remove(self, name):
        self.backends = [b for b in self.backends if b.name != name]
        self.table = cumulative(self.backends)

    def names(self):
        return [backend.name for backend in self.backends]

    def pick(self):
        """The next backend in weighted rotation."""
        if not self.backends:
            raise NoBackends("nothing to pick from")
        chosen = resolve(self.table, self.cursor)
        self.cursor += 1
        return chosen
