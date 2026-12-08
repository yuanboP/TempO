
"""Chunks of a consignment."""


class Chunk:
    """A run of bytes on the wire.

    The payload is held privately; `bytes()` is how a caller takes a copy of it.
    """

    def __init__(self, payload):
        self._payload = bytes(payload)

    def bytes(self):
        """A copy of this chunk's bytes."""
        return bytes(self._payload)

    def width(self):
        return len(self._payload)

    def fold(self, acc):
        """Fold this chunk into a running accumulator without handing out a copy."""
        for byte in self._payload:
            acc = (acc * 131 + byte) % 4_294_967_291
        return acc
