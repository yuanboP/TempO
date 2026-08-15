
"""Reports over a store."""

from .hashing import short


def label(blob_id, digest):
    """A one-line label for a blob."""
    return f"{blob_id} ({short(digest)})"


def head_of(store, blob_id, n=8):
    """The first few bytes of a blob."""
    return store.read(blob_id)[:n]


def is_empty(store, blob_id):
    """Whether a blob holds nothing."""
    return len(store.read(blob_id)) == 0
