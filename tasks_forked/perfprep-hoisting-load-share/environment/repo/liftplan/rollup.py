"""Mass arithmetic over a crate assembly."""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Entry:
    """What the loft knows about one crate once an assembly has been read."""

    tag: str
    net_kg: float
    rolled_kg: float
    parent: Optional[str]
    depth: int


def net_mass(crate):
    """Mass of one crate on its own: the tare plus whatever is packed in it."""
    total = crate.tare_kg
    for item in crate.items:
        total += item.kg
    return total


def subtree_mass(crate):
    """Mass of ``crate`` together with every crate nested inside it."""
    total = net_mass(crate)
    for child in crate.nested:
        total += subtree_mass(child)
    return total


class Rollup:
    """Mass figures for every crate in one assembly, keyed by stencil tag."""

    def __init__(self, entries):
        self._entries = entries

    def entry(self, tag):
        return self._entries[tag]

    def tags(self):
        return list(self._entries)

    def children_of(self, tag):
        return [e.tag for e in self._entries.values() if e.parent == tag]

    def heaviest(self, n=1):
        ordered = sorted(self._entries.values(), key=lambda e: -e.rolled_kg)
        return [e.tag for e in ordered[:n]]

    def __contains__(self, tag):
        return tag in self._entries

    def __len__(self):
        return len(self._entries)


def build_rollup(root):
    """Read an assembly and return the :class:`Rollup` describing it."""
    entries = {}

    def visit(crate, parent, depth):
        net = net_mass(crate)
        rolled = net
        for child in crate.nested:
            rolled += visit(child, crate.tag, depth + 1)
        entries[crate.tag] = Entry(crate.tag, net, rolled, parent, depth)
        return rolled

    visit(root, None, 0)
    return Rollup(entries)
