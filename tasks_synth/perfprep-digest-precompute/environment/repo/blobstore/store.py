
"""The store."""

from .hashing import digest_of
from .packing import pack, unpack


class MissingBlob(KeyError):
    """Raised when a blob id is not in the store."""


class Store:
    """Blobs, held packed, keyed by id."""

    def __init__(self):
        self._packed = {}
        self._catalog = {}
        self._order = []

    def put(self, blob_id, data):
        """Write a blob."""
        data = bytes(data)
        self._packed[blob_id] = pack(data)
        self._catalog[blob_id] = {"key": digest_of(data), "bytes": len(data)}
        if blob_id not in self._order:
            self._order.append(blob_id)
        return blob_id

    def read(self, blob_id):
        """The bytes of a blob."""
        try:
            packed = self._packed[blob_id]
        except KeyError:
            raise MissingBlob(blob_id) from None
        return unpack(packed)

    def ids(self):
        """Every blob id, in insertion order."""
        return list(self._order)

    def catalog(self):
        """The catalog entry of every blob, by id."""
        return {blob_id: dict(entry) for blob_id, entry in self._catalog.items()}

    def packed_size(self, blob_id):
        """How much room a blob takes on disk."""
        if blob_id not in self._packed:
            raise MissingBlob(blob_id)
        return len(self._packed[blob_id])
