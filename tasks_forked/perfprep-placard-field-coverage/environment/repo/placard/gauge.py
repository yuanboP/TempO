"""Physical measurements taken off a plate."""

from . import registry


def _rows(blocks):
    total = 0
    for block in blocks:
        if block.kind == "group":
            total += 1 + _rows(block.children)
        else:
            total += 1
    return total


def plate_height(plate):
    """Number of printed rows on a plate."""
    entry = registry.compiled(plate["stock"])
    return _rows(entry.sheet.blocks)


def field_slots(plate):
    """Field names the plate's stock declares."""
    return registry.compiled(plate["stock"]).sheet.declared_fields()


def run_heights(run):
    return [plate_height(plate) for plate in run]


def tallest(run):
    best = None
    for plate in run:
        height = plate_height(plate)
        if best is None or height > best[1]:
            best = (plate, height)
    return best
