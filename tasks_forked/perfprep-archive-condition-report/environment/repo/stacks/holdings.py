"""Holdings statistics for the annual return."""

from .reader import ReelReader


def emulsion_tally(catalog, collection):
    """How many exposures in COLLECTION were struck on each emulsion."""
    reader = ReelReader(catalog)
    tally = {}
    for ref in catalog.refs_in(collection):
        frame = reader.read_frame(ref)
        tally[frame.emulsion] = tally.get(frame.emulsion, 0) + 1
    return dict(sorted(tally.items()))


def mean_density(catalog, collection):
    """Mean measured density across COLLECTION, or 0.0 if it is empty."""
    refs = catalog.refs_in(collection)
    if not refs:
        return 0.0
    reader = ReelReader(catalog)
    total = 0.0
    for ref in refs:
        total += reader.read_frame(ref).density
    return total / len(refs)


def faintest(catalog, collection):
    """The reference in COLLECTION with the lowest density, or None."""
    refs = catalog.refs_in(collection)
    if not refs:
        return None
    reader = ReelReader(catalog)
    return min(refs, key=lambda ref: (reader.read_frame(ref).density, ref))
