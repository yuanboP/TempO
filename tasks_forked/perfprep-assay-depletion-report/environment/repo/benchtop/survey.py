"""Whole-plate photometric passes."""

from .readings import counts_to_od
from .registers import well_address


def plate_snapshot(link, plate):
    """Optical density of every well, keyed by well id."""
    wells = list(plate.wells)
    raw = link.read_channels([well_address(w.row, w.col) for w in wells])
    return dict((well.well_id, counts_to_od(value)) for well, value in zip(wells, raw))


def saturation_scan(link, plate, ceiling_od):
    """Ids of the wells sitting at or above the ceiling."""
    wells = list(plate.wells)
    raw = link.read_channels([well_address(w.row, w.col) for w in wells])
    hot = []
    for well, value in zip(wells, raw):
        if counts_to_od(value) >= ceiling_od:
            hot.append(well.well_id)
    return hot


def row_means(link, plate):
    """Mean optical density per plate row."""
    wells = list(plate.wells)
    raw = link.read_channels([well_address(w.row, w.col) for w in wells])
    buckets = {}
    for well, value in zip(wells, raw):
        buckets.setdefault(well.row, []).append(counts_to_od(value))
    return dict((row, round(sum(vals) / len(vals), 4)) for row, vals in buckets.items())


def blank_corrected(link, plate, blank_ids):
    """Optical density of every well with the mean of the blanks removed."""
    wells = list(plate.wells)
    raw = link.read_channels([well_address(w.row, w.col) for w in wells])
    reading = dict((well.well_id, counts_to_od(value)) for well, value in zip(wells, raw))
    blanks = [reading[well_id] for well_id in blank_ids]
    if not blanks:
        raise ValueError("at least one blank is required")
    offset = sum(blanks) / len(blanks)
    return dict((well_id, round(od - offset, 4)) for well_id, od in reading.items())
