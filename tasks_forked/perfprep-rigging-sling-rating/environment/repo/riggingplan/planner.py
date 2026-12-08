"""Turning a rig into a rigging plan, one entry per point."""

from dataclasses import dataclass

from . import limits
from .loads import tabulate
from .rig import children, tag_of
from .sling import select_sling


@dataclass(eq=False)
class Entry:
    tag: str
    depth: int
    load_kg: float
    sling_code: str
    flags: tuple


@dataclass(eq=False)
class Plan:
    entries: tuple

    def by_tag(self, tag):
        for entry in self.entries:
            if entry.tag == tag:
                return entry
        raise KeyError(tag)

    def flagged(self):
        return tuple(entry for entry in self.entries if entry.flags)

    def sling_codes(self):
        return tuple(entry.sling_code for entry in self.entries)

    def __len__(self):
        return len(self.entries)


class _Context:
    def __init__(self, table, catalog):
        self.table = table
        self.catalog = catalog


def plan(rig, catalog):
    """Plan every point of *rig* top-down."""
    ctx = _Context(tabulate(rig), catalog)
    out = []
    _descend(rig, ctx, 0, out)
    return Plan(tuple(out))


def _descend(node, ctx, depth, out):
    out.append(_entry(node, ctx, depth))
    for leg in children(node):
        _descend(leg, ctx, depth + 1, out)


def _entry(node, ctx, depth):
    sling = select_sling(node, ctx.catalog)
    return Entry(
        tag=tag_of(node),
        depth=depth,
        load_kg=ctx.table.total(node),
        sling_code=sling.code,
        flags=limits.audit(node, ctx.table),
    )
