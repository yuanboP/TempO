
"""What the store records about a blob when it is written."""

from .hashing import digest_of


def summarise(data):
    """The catalog entry for a blob's contents."""
    return {"key": digest_of(data), "bytes": len(data)}
