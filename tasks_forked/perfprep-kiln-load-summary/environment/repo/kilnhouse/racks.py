"""Sorting greenware onto kiln shelves."""

from collections import defaultdict

SHELF_WIDTH_CM = 60


def plan_rack(studio, pieces):
    """Group piece tags by the peak cone their glaze wants."""
    book = studio.profile_book()
    shelves = defaultdict(list)
    for piece in pieces:
        found = book.get(piece.glaze_code)
        if found is None:
            continue
        shelves[found.peak_cone].append(piece.tag)
    return {cone: sorted(tags) for cone, tags in shelves.items()}


def rack_conflicts(studio, pieces):
    """Tags that ask for a different atmosphere than their shelf settled on."""
    book = studio.profile_book()
    settled = {}
    conflicts = []
    for piece in pieces:
        found = book.get(piece.glaze_code)
        if found is None:
            continue
        first = settled.setdefault(found.peak_cone, found.atmosphere)
        if found.atmosphere != first:
            conflicts.append(piece.tag)
    return sorted(conflicts)


def shelf_count(pieces):
    """How many shelves the pieces need, ignoring their glazes."""
    used = 0
    shelves = 1
    for piece in sorted(pieces, key=lambda item: item.tag):
        if used + piece.shelf_cm > SHELF_WIDTH_CM:
            shelves += 1
            used = 0
        used += piece.shelf_cm
    return shelves
