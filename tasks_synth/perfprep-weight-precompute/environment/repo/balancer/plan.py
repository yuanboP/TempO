
"""Capacity planning."""

from .weights import select


def share_of(backends, name):
    """What fraction of draws a backend should take."""
    total = sum(backend.weight for backend in backends)
    if not total:
        return 0.0
    for backend in backends:
        if backend.name == name:
            return backend.weight / total
    return 0.0


def busiest(backends):
    """The backend with the largest share."""
    return max(backends, key=lambda backend: backend.weight).name


def landing(backends, draw):
    """Where one draw lands."""
    return select(backends, draw)
