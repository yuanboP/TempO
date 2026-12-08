"""Splitting a draft into weaving passes."""

from dataclasses import dataclass
from typing import Tuple

from . import blocks, span


@dataclass
class Pass:
    """One trip of the shuttle: a run of sections and the threads they use."""

    sections: Tuple[str, ...]
    used: int


def plan_passes(draft):
    """Group the draft's top level sections into passes that fit the loom."""
    table = span.SpanTable(draft.root)
    passes = []
    current = []
    used = 0
    for section in blocks.children(draft.root):
        width = table.of(section)
        if current and not span.fits(used + width, draft.width):
            passes.append(Pass(tuple(current), used))
            current = []
            used = 0
        current.append(blocks.label(section))
        used += width
    if current:
        passes.append(Pass(tuple(current), used))
    return passes


def idle_threads(draft):
    """Threads left unused on the beam by each pass."""
    return [draft.width - p.used for p in plan_passes(draft)]


def oversized(draft):
    """Labels of the blocks that do not fit the loom on their own."""
    table = span.SpanTable(draft.root)
    out = []
    for block in blocks.walk(draft.root):
        if not span.fits(table.of(block), draft.width):
            out.append(blocks.label(block))
    return out
