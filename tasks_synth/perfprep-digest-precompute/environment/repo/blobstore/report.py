
"""Reports over a store."""

from .hashing import digest_of, short


def entry(store, blob_id):
    """One blob's id, digest and size."""
    data = store.read(blob_id)
    return (blob_id, digest_of(data), len(data))


def label(blob_id, digest):
    """A one-line label for a blob."""
    return f"{blob_id} ({short(digest)})"


def head_of(store, blob_id, n=8):
    """The first few bytes of a blob."""
    return store.read(blob_id)[:n]


def is_empty(store, blob_id):
    """Whether a blob holds nothing."""
    return len(store.read(blob_id)) == 0
