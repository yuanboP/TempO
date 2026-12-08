"""Wire access to the regional stock registry."""

from collections import namedtuple

Receipt = namedtuple("Receipt", "seq book reference")


class ConduitError(RuntimeError):
    """Raised when the registry refuses a posting."""


class Conduit:
    """A link to the registry that a hatchery posts its movements to."""

    def __init__(self, node="registry.inland"):
        self.node = node
        self.rounds = 0
        self._seq = 0
        self._sent = []

    def push(self, book, frames):
        """Post ``frames`` against ``book`` and return one receipt per frame."""
        frames = list(frames)
        if not frames:
            return []
        if not book:
            raise ConduitError("a posting needs a book")
        self.rounds += 1
        stamp = self._handshake(book)
        receipts = []
        for frame in frames:
            if not isinstance(frame, dict):
                raise ConduitError("frames must be mappings")
            self._seq += 1
            receipts.append(Receipt(self._seq, book, "%s-%06d" % (stamp, self._seq)))
        self._sent.append((book, frames))
        return receipts

    def sent(self):
        return list(self._sent)

    def _handshake(self, book):
        token = 0
        for ch in "%s/%s" % (self.node, book):
            token = (token * 131 + ord(ch)) % 99991
        return "%s%05d" % (book[-2:].upper(), token)
