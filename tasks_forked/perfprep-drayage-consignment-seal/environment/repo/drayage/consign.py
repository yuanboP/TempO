
"""Consignments."""

from .chunks import Chunk
from .sinks import CountingSink


class Spent(RuntimeError):
    """Raised when a one-shot consignment is written twice."""


class Consignment:
    """Something that writes itself to a sink."""

    def write_to(self, sink):
        raise NotImplementedError


class ListConsignment(Consignment):
    """A consignment held as a list of chunks."""

    def __init__(self, chunks):
        self.chunks = [c if isinstance(c, Chunk) else Chunk(c) for c in chunks]

    def write_to(self, sink):
        for chunk in self.chunks:
            sink.accept(chunk)


class OneShot(Consignment):
    """A consignment that may be written exactly once."""

    def __init__(self, chunks):
        self.chunks = [c if isinstance(c, Chunk) else Chunk(c) for c in chunks]
        self.written = False

    def write_to(self, sink):
        if self.written:
            raise Spent("this consignment has already been written")
        self.written = True
        for chunk in self.chunks:
            sink.accept(chunk)


def width_of(consignment):
    """How wide a consignment is."""
    sink = CountingSink()
    consignment.write_to(sink)
    return sink.width


def chunk_count(consignment):
    """How many chunks a consignment writes."""
    sink = CountingSink()
    consignment.write_to(sink)
    return sink.chunks
