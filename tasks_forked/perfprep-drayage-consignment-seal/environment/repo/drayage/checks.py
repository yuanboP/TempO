
"""Checks over a consignment."""

from .sinks import BufferSink


def materialise(consignment):
    """Every byte a consignment writes."""
    sink = BufferSink()
    consignment.write_to(sink)
    return sink.collected()


def preview(consignment, n):
    """The first n bytes a consignment writes."""
    return materialise(consignment)[:n]

def empty(consignment):
    """Whether a consignment writes anything at all."""
    from .consign import width_of

    return width_of(consignment) == 0
