
"""Sinks a consignment writes to."""


class CountingSink:
    """Measures a consignment as it goes by."""

    def __init__(self):
        self.width = 0
        self.chunks = 0

    def accept(self, chunk):
        self.width += chunk.width()
        self.chunks += 1


class SealSink:
    """Seals a consignment as it goes by."""

    def __init__(self):
        self.acc = 7

    def accept(self, chunk):
        self.acc = chunk.fold(self.acc)

    def seal(self):
        return f"{self.acc:08x}"


class BufferSink:
    """Holds a consignment."""

    def __init__(self):
        self.parts = []

    def accept(self, chunk):
        self.parts.append(chunk.bytes())

    def collected(self):
        return b"".join(self.parts)


def seal_of(payload):
    """The seal of a run of bytes already in hand."""
    acc = 7
    for byte in payload:
        acc = (acc * 131 + byte) % 4_294_967_291
    return f"{acc:08x}"
