"""Grouping finished lots into shipping bands."""

from .lots import Lot


def band_edges(low, high, count):
    """Return *count* + 1 evenly spaced edges spanning [low, high]."""
    if count < 1:
        raise ValueError("count must be positive")
    step = (high - low) / count
    return tuple(low + step * index for index in range(count + 1))


def label_band(value, edges):
    """Return the index of the band in *edges* holding *value*."""
    for index in range(len(edges) - 1):
        if value < edges[index + 1]:
            return index
    return len(edges) - 2


def sort_by_depth(readings, count=4):
    """Group (lot_id, lightness) readings into *count* depth bands."""
    if not readings:
        return []
    lightness = [reading[1] for reading in readings]
    edges = band_edges(min(lightness), max(lightness) + 1e-9, count)
    bands = [[] for _ in range(count)]
    for lot_id, value in readings:
        bands[label_band(value, edges)].append(lot_id)
    return bands


def relabel(lots, prefix):
    """Return *lots* with their ids carrying *prefix*."""
    return [Lot(prefix + lot.lot_id, lot.reflectance) for lot in lots]
