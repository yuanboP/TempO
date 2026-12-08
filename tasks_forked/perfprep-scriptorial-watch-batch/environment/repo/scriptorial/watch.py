
"""Watching a shelfmark for changes."""

from .store import NotHeld


def fetch(repository, shelfmark):
    """The repository's current entry, whatever any store holds."""
    return repository.get(shelfmark)


def changed(store, shelfmark):
    """Whether the repository disagrees with what the store holds."""
    held = store.cached(shelfmark)
    if held is None:
        return True
    return fetch(store.repository, shelfmark) != held


def watch(store, shelfmark):
    """The entry a watcher would report now."""
    fresh = fetch(store.repository, shelfmark)
    store.put(shelfmark, fresh)
    return fresh
