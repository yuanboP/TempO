"""Framed transport to the analyzer head.

The head answers one frame at a time; a frame carries up to FRAME_LIMIT
channel addresses and comes back with their values in the same order.
"""

FRAME_LIMIT = 96


class LinkError(Exception):
    """Raised when the head rejects a frame."""


class InstrumentLink:
    def __init__(self, cells, frame_limit=FRAME_LIMIT):
        self._cells = dict(cells)
        self.frame_limit = int(frame_limit)
        if self.frame_limit < 1:
            raise ValueError("frame_limit must be positive")

    def exchange(self, frame):
        """Put one frame on the wire and hand back the head's answer."""
        frame = tuple(frame)
        if not frame:
            raise LinkError("empty frame")
        if len(frame) > self.frame_limit:
            raise LinkError("frame of %d exceeds limit %d" % (len(frame), self.frame_limit))
        answer = []
        for address in frame:
            if address not in self._cells:
                raise LinkError("unmapped address 0x%04x" % address)
            answer.append(self._cells[address])
        return tuple(answer)

    def read_channels(self, addresses):
        """Values of the given channels, in the order asked for."""
        addresses = list(addresses)
        if not addresses:
            return ()
        values = []
        for start in range(0, len(addresses), self.frame_limit):
            values.extend(self.exchange(addresses[start:start + self.frame_limit]))
        return tuple(values)

    def load(self, address, value):
        """Bench aid: seat a value in a channel without touching the wire."""
        self._cells[int(address)] = int(value)
