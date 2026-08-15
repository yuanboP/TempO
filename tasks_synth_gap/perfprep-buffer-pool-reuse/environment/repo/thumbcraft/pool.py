"""Scratch buffer pool."""


class BufferPool:
    """A pool of scratch bytearray blocks."""

    def __init__(self):
        self._idle = []

    def checkout(self, capacity):
        for i, block in enumerate(self._idle):
            if len(block) >= capacity:
                del self._idle[i]
                block[:] = bytes(len(block))
                return block
        return bytearray(capacity)

    def restore(self, block):
        self._idle.append(block)


scratch = BufferPool()
