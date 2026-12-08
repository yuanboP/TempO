"""Span lookup for every block of a draft."""

from .blocks import walk


class SpanTable:
    """The span of every block in a draft, keyed by the block itself."""

    __slots__ = ("_spans",)

    def __init__(self, spans):
        self._spans = spans

    @classmethod
    def build(cls, root):
        spans = {}
        for block in reversed(list(walk(root))):
            acc = block.threads
            for child in block.children:
                acc += spans[child]
            spans[block] = acc * block.repeat
        return cls(spans)

    def of(self, block):
        return self._spans[block]

    def __contains__(self, block):
        return block in self._spans

    def __len__(self):
        return len(self._spans)
