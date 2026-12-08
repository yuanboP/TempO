"""Cross checking the stock file against a physical floor count."""

from .index import RackIndex


def discrepancies(cellar, counted):
    """Bottles counted on the floor that the stock file does not know about."""
    racked = RackIndex(cellar)
    return [bottle for bottle in counted if bottle not in racked]


def crowded_keys(cellar):
    """Keys occupying more than one slot, worst first."""
    racked = RackIndex(cellar)
    crowded = [
        (key, len(racked.matches_key(key)))
        for key in racked.keys()
        if len(racked.matches_key(key)) > 1
    ]
    crowded.sort(key=lambda pair: (-pair[1], pair[0]))
    return crowded


def unracked(cellar):
    """Stock file rows that were never given a rack position."""
    return [bottle for bottle in cellar if not bottle.bay]
