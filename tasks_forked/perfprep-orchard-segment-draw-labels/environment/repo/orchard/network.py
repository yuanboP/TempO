"""Topology of a drip block.

A block is a tree of tapping points: one header at the pump, branches that
split it, and laterals carrying the emitters out along a tree row.
"""

from dataclasses import dataclass, field


KINDS = ("header", "branch", "lateral")


@dataclass
class Node:
    """One tapping point on the manifold."""

    key: str
    kind: str
    emitters: int = 0
    emitter_rate: float = 0.0
    elevation: float = 0.0
    children: list = field(default_factory=list)

    def __post_init__(self):
        if self.kind not in KINDS:
            raise ValueError("unknown tapping kind: %r" % (self.kind,))

    def walk(self):
        yield self
        for child in self.children:
            for node in child.walk():
                yield node


def from_spec(spec, key="root"):
    """Build a node tree from nested plain dicts."""
    node = Node(
        key=key,
        kind=spec.get("kind", "lateral"),
        emitters=spec.get("emitters", 0),
        emitter_rate=spec.get("emitter_rate", 0.0),
        elevation=spec.get("elevation", 0.0),
    )
    for index, child in enumerate(spec.get("children", ())):
        node.children.append(from_spec(child, "%s.%d" % (key, index)))
    return node


def node_count(root):
    return sum(1 for _ in root.walk())


def keys(root):
    return [node.key for node in root.walk()]


def depth_of(key):
    return key.count(".")
