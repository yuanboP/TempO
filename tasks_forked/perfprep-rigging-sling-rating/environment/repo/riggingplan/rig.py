"""Geometry of a lifting rig.

A rig is a tree.  Spreader bars hang from the point above them and carry
further legs; picks are the terminal items being lifted.
"""

from dataclasses import dataclass, field


@dataclass(eq=False)
class Pick:
    """A single item on the hook."""

    tag: str
    mass_kg: float


@dataclass(eq=False)
class Bar:
    """A spreader bar with its own tare and the legs hanging off it."""

    tag: str
    tare_kg: float
    legs: list = field(default_factory=list)


def children(node):
    """The legs hanging directly off *node*."""
    if isinstance(node, Bar):
        return tuple(node.legs)
    return ()


def dead_weight(node):
    """What *node* itself contributes, ignoring anything below it."""
    if isinstance(node, Bar):
        return node.tare_kg
    return node.mass_kg


def tag_of(node):
    return node.tag


def walk(node):
    """Pre-order walk of the rig rooted at *node*."""
    yield node
    for leg in children(node):
        yield from walk(leg)


def depth_of(root, target):
    """How many bars sit between *target* and *root*."""
    stack = [(root, 0)]
    while stack:
        node, depth = stack.pop()
        if node is target:
            return depth
        for leg in children(node):
            stack.append((leg, depth + 1))
    raise LookupError(tag_of(target))
