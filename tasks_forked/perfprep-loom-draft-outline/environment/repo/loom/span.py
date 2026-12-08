"""Warp spans.

The span of a block is how many warp threads it covers once its children
have been laid out.
"""

from . import blocks


def fold_span(block, child_spans):
    """The span of a block, given the spans of its children."""
    if isinstance(block, blocks.Motif):
        return len(block.threads)
    if isinstance(block, blocks.Band):
        return sum(child_spans)
    if isinstance(block, blocks.Repeat):
        return child_spans[0] * block.times
    if isinstance(block, blocks.Mirror):
        return child_spans[0] * 2
    raise TypeError("not a block: %r" % (block,))


def measure(block):
    """The span of a block."""
    return fold_span(block, [measure(child) for child in blocks.children(block)])


class SpanTable:
    """Spans for every block under a root."""

    def __init__(self, root):
        self._spans = {}
        self._keep = []
        self._fill(root)

    def _fill(self, block):
        kids = blocks.children(block)
        child_spans = [self._fill(child) for child in kids]
        value = fold_span(block, child_spans)
        self._spans[id(block)] = value
        self._keep.append(block)
        return value

    def of(self, block):
        """The span recorded for `block`."""
        try:
            return self._spans[id(block)]
        except KeyError:
            raise KeyError("block is not under this table's root")

    def __len__(self):
        return len(self._spans)


def fits(span_value, width):
    """Whether a span sits inside a loom of `width` threads."""
    return span_value <= width
