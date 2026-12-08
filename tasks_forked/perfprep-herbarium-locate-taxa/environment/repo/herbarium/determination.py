
"""Determining specimens against a flora."""

from .flora import UnknownTaxon


def determine(flora, name):
    """The taxon a determination points at."""
    return flora.named(name)


def ranks(flora, names):
    """The rank of each named taxon the flora carries."""
    out = {}
    for name in names:
        if flora.carries(name) and name not in out:
            out[name] = flora.named(name).rank
    return out


def sheets(flora, names):
    """The sheet numbers behind a determination list, in the order given."""
    return [flora.named(n).sheet for n in names if flora.carries(n)]
