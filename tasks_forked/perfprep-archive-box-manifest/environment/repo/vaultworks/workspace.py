"""Workspaces.

A workspace is a reading desk with a pool of shelf readers behind it. The vault
keeps one shared desk standing for the day's work; a scoped desk can be opened
where the readers must be put back before the caller returns.
"""

from contextlib import contextmanager

from . import catalog
from .readers import ReaderPool


class Workspace:
    def __init__(self, pool=None):
        self._pool = pool if pool is not None else ReaderPool()

    def fetch(self, ref):
        """Read `ref` off whichever shelf holds it."""
        return self._pool.lease(catalog.shelf_of(ref)).read(ref)

    def shelves_in_use(self):
        return self._pool.mounted()

    def close(self):
        self._pool.drain()


_SHARED = None


def shared_workspace():
    """The desk the vault keeps standing."""
    global _SHARED
    if _SHARED is None:
        _SHARED = Workspace()
    return _SHARED


@contextmanager
def open_workspace():
    """A scoped desk; its readers are put back on the way out."""
    desk = Workspace()
    try:
        yield desk
    finally:
        desk.close()


def fetch_folio(ref):
    """Read one folio off the shelves."""
    with open_workspace() as desk:
        return desk.fetch(ref)
