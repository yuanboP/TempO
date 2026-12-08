"""Measurements taken directly off a block tree."""

from .blocks import walk


def measure_span(block):
    """Warp threads laid down by ``block`` and everything under it.

    A block contributes its own threads plus the threads of its children,
    and the whole lot is multiplied by the block's repeat count.
    """

    def total(node):
        acc = node.threads
        for child in node.children:
            acc += total(child)
        return acc * node.repeat

    return total(block)


def measure_depth(block):
    """Number of block levels at ``block``, counting ``block`` itself."""
    if not block.children:
        return 1
    return 1 + max(measure_depth(child) for child in block.children)


def count_blocks(block):
    """How many blocks sit at or under ``block``."""
    return sum(1 for _ in walk(block))
