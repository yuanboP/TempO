
"""The graph."""


class UnknownPackage(KeyError):
    """Raised for a package name the graph has never seen."""


class Package:
    """One package and the names it requires."""

    def __init__(self, name, requires=()):
        self.name = name
        self._requires = tuple(requires)

    def requirements(self):
        """The names this package requires directly."""
        return self._requires

    def __repr__(self):
        return f"Package({self.name!r})"


class Graph:
    """Packages and the edges between them."""

    def __init__(self):
        self.packages = {}

    def add(self, name, requires=()):
        self.packages[name] = Package(name, requires)
        return self.packages[name]

    def get(self, name):
        try:
            return self.packages[name]
        except KeyError:
            raise UnknownPackage(name) from None

    def names(self):
        return list(self.packages)

    def dependencies_of(self, name):
        """Every package this one requires, directly or transitively."""
        self.get(name)
        seen = set()
        stack = list(self.get(name).requirements())
        while stack:
            current = stack.pop()
            if current in seen:
                continue
            seen.add(current)
            if current in self.packages:
                stack.extend(self.get(current).requirements())
        return sorted(seen)
