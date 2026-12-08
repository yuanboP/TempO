"""Motif blocks: the tree a draft is written in.

A draft is a tree of blocks laid out across the warp.  Every block covers a
whole number of warp ends; the three block kinds compose left to right.
"""

from dataclasses import dataclass, field
from itertools import count
from typing import List, Tuple

_uid = count(1)


def _next_uid() -> int:
    return next(_uid)


@dataclass
class Pick:
    """A single weft pick raising a fixed set of shafts."""

    tag: str
    ends: int
    shafts: Tuple[int, ...] = ()
    uid: int = field(default_factory=_next_uid, compare=False, repr=False)


@dataclass
class Band:
    """Children laid side by side across the warp."""

    tag: str
    children: List[object] = field(default_factory=list)
    uid: int = field(default_factory=_next_uid, compare=False, repr=False)


@dataclass
class Repeat:
    """A child block repeated across the warp."""

    tag: str
    count: int
    child: object = None
    uid: int = field(default_factory=_next_uid, compare=False, repr=False)


def children_of(block):
    if isinstance(block, Band):
        return list(block.children)
    if isinstance(block, Repeat):
        return [block.child]
    return []


def walk(block):
    """Yield every block in the subtree, parents before children."""
    stack = [block]
    while stack:
        node = stack.pop()
        yield node
        stack.extend(reversed(children_of(node)))
