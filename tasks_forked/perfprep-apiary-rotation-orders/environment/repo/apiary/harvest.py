"""Building the pull list for an extraction run."""

from .matching import frame_lookup, normalise_tag
from .models import HarvestRow

DRAWN_THRESHOLD = 2000


def harvest_manifest(hive, tags):
    """One row per requested tag, in the order the tags were requested."""
    table = frame_lookup(hive)
    rows = []
    for tag in tags:
        frame = table.get(normalise_tag(tag))
        if frame is None:
            rows.append(HarvestRow(tag, 0, False))
            continue
        rows.append(HarvestRow(frame.tag, frame.honey_cells,
                               frame.honey_cells >= DRAWN_THRESHOLD))
    return rows


def total_stores(hive, tags):
    """Honey cells across the requested tags."""
    table = frame_lookup(hive)
    total = 0
    for tag in tags:
        frame = table.get(normalise_tag(tag))
        if frame is not None:
            total += frame.honey_cells
    return total
