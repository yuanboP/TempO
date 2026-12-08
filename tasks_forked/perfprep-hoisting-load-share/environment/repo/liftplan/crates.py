"""Crate assemblies: the things a rigging loft actually hooks onto."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Item:
    """A single packed article inside a crate."""

    label: str
    kg: float


@dataclass
class Crate:
    """A crate, optionally holding other crates nested inside it.

    ``tag`` is the stencil on the outside of the crate and is unique within an
    assembly. ``tare_kg`` is the empty crate itself; ``items`` are the articles
    packed directly into it; ``nested`` are whole crates struck down inside it.
    """

    tag: str
    tare_kg: float = 0.0
    items: list = field(default_factory=list)
    nested: list = field(default_factory=list)

    def stow(self, crate):
        """Strike ``crate`` down inside this one and hand it back."""
        self.nested.append(crate)
        return crate

    def pack(self, label, kg):
        """Pack a loose article directly into this crate."""
        self.items.append(Item(label, kg))
        return self


def walk(crate):
    """Yield ``crate`` and everything nested inside it, outermost first."""
    yield crate
    for child in crate.nested:
        yield from walk(child)


def find(root, tag):
    """Return the crate stencilled ``tag`` somewhere under ``root``."""
    for crate in walk(root):
        if crate.tag == tag:
            return crate
    raise KeyError(tag)


def duplicate_tags(root):
    """Return the tags that appear more than once under ``root``."""
    seen = {}
    for crate in walk(root):
        seen[crate.tag] = seen.get(crate.tag, 0) + 1
    return sorted(tag for tag, n in seen.items() if n > 1)
