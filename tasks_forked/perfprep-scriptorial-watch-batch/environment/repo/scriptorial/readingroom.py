
"""The reading-room path."""

from .store import NotHeld


def serve(store, shelfmark):
    """One entry: the store first, the repository only if it must."""
    got = store.cached(shelfmark)
    if got is not None:
        return got
    fresh = store.repository.get(shelfmark)
    store.put(shelfmark, fresh)
    return fresh


def serve_all(store, shelfmarks):
    """A reading list, served the same way."""
    out = []
    for shelfmark in shelfmarks:
        try:
            out.append(serve(store, shelfmark))
        except NotHeld:
            continue
    return out


def held_locally(store, shelfmarks):
    """Which of these the store can already answer, in the order given."""
    return [s for s in shelfmarks if store.cached(s) is not None]
