"""Block types that make up a jacquard draft.

A draft is a tree.  Leaves are motifs -- a fixed run of heddle numbers.
The other blocks arrange their children across the warp.
"""

from dataclasses import dataclass, field
from typing import Tuple


@dataclass
class Motif:
    """A literal run of heddles."""

    name: str
    threads: Tuple[int, ...]


@dataclass
class Band:
    """Children laid side by side, left to right."""

    parts: Tuple["Block", ...]


@dataclass
class Repeat:
    """A child laid down `times` in a row."""

    child: "Block"
    times: int


@dataclass
class Mirror:
    """A child followed by its reflection."""

    child: "Block"


Block = object


@dataclass
class Draft:
    """A named draft together with the loom it is cut for."""

    name: str
    root: Block
    width: int
    notes: Tuple[str, ...] = field(default=())


def children(block):
    """The direct children of a block, left to right."""
    if isinstance(block, Motif):
        return ()
    if isinstance(block, Band):
        return tuple(block.parts)
    if isinstance(block, Repeat):
        return (block.child,)
    if isinstance(block, Mirror):
        return (block.child,)
    raise TypeError("not a block: %r" % (block,))


def walk(block):
    """Every block in the subtree, parents before children."""
    yield block
    for child in children(block):
        for sub in walk(child):
            yield sub


def label(block):
    """The short tag used for a block in listings."""
    if isinstance(block, Motif):
        return "motif:" + block.name
    if isinstance(block, Band):
        return "band"
    if isinstance(block, Repeat):
        return "repeat*%d" % block.times
    if isinstance(block, Mirror):
        return "mirror"
    raise TypeError("not a block: %r" % (block,))
