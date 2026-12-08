"""Reports run off the cellar inventory."""

from __future__ import annotations

from .appellation import build_index
from .model import slot_of


def appellation_totals(bottles):
    """Bottle count per canonical appellation, label ordered."""
    index = build_index(bottles)
    totals = {}
    for position, bottle in enumerate(bottles):
        label = index.labels[index.codes[position]]
        totals[label] = totals.get(label, 0) + 1
    return dict(sorted(totals.items()))


def vintage_spread(bottles):
    """Oldest and newest vintage held under each appellation."""
    index = build_index(bottles)
    spread = {}
    for position, bottle in enumerate(bottles):
        if bottle.vintage is None:
            continue
        label = index.labels[index.codes[position]]
        low, high = spread.get(label, (bottle.vintage, bottle.vintage))
        spread[label] = (min(low, bottle.vintage), max(high, bottle.vintage))
    return dict(sorted(spread.items()))


def large_formats(bottles):
    """Anything bigger than a standard bottle, with its appellation."""
    index = build_index(bottles)
    rows = []
    for position, bottle in enumerate(bottles):
        if bottle.format_ml <= 750:
            continue
        label = index.labels[index.codes[position]]
        rows.append((slot_of(bottle), label, bottle.format_ml))
    return rows
