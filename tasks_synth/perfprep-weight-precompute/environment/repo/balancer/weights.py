
"""Weight tables."""


class Backend:
    """One backend and its share."""

    def __init__(self, name, weight=1):
        self.name = name
        self.weight = weight

    def __repr__(self):
        return f"Backend({self.name!r}, {self.weight})"


def cumulative(backends):
    """(names, running totals, total) for a set of backends."""
    names = []
    running = []
    total = 0
    for backend in backends:
        total += backend.weight
        names.append(backend.name)
        running.append(total)
    return names, running, total


def resolve(table, draw):
    """The backend whose range contains this draw."""
    names, running, total = table
    if total == 0:
        return None
    point = draw % total
    for name, edge in zip(names, running):
        if point < edge:
            return name
    return names[-1]


def select(backends, draw):
    """The backend a draw lands on."""
    return resolve(cumulative(backends), draw)
