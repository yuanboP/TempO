"""Canonical pool marks and the binned layout derived from them."""

from lockbook.passage import Passage
from lockbook.slots import reduce_slots


def stamp_pool(name):
    if not isinstance(name, str):
        raise TypeError("pool name must be a string")
    chars = []
    prev_space = False
    for ch in name.strip():
        if ch.isspace():
            if not prev_space:
                chars.append(" ")
            prev_space = True
        else:
            chars.append(ch.upper())
            prev_space = False
    folded = "".join(chars)
    acc = 2166136261
    for i, ch in enumerate(folded):
        acc ^= (ord(ch) + i) & 0xFF
        acc = (acc * 16777619) & 0xFFFFFFFF
    return f"{folded}:{acc:08x}"


def bin_passages(names):
    legend = []
    found = {}
    slots = []
    for name in names:
        mark = stamp_pool(name)
        slot = found.get(mark)
        if slot is None:
            slot = len(legend)
            found[mark] = slot
            legend.append(mark)
        slots.append(slot)
    return slots, legend


def echo_passages(passages, key, field, op="total"):
    if op not in ("total", "peak"):
        raise ValueError(op)
    if field not in Passage.field_names():
        raise KeyError(field)
    if key not in Passage.grouping_names() and key not in Passage.field_names():
        raise KeyError(key)
    names = [getattr(p, key) for p in passages]
    slots, legend = bin_passages(names)
    values = [getattr(p, field) for p in passages]
    pooled = reduce_slots(slots, legend, values, op)
    return [pooled[s] for s in slots]
