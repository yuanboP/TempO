"""Cloth constants.

A recipe is a set of dye channel loadings.  What ends up on the cloth also
depends on what the cloth does to the dye, so every projection is taken against
one of the substrates below.
"""

SUBSTRATES = ("poplin", "twill", "jersey")

_ABSORPTION = {
    "poplin": (0.94, 0.91, 0.88),
    "twill": (0.86, 0.90, 0.83),
    "jersey": (1.02, 0.97, 1.05),
}

_BLEED = {
    "poplin": 0.012,
    "twill": 0.021,
    "jersey": 0.007,
}


def known(substrate):
    """True when the substrate has published constants."""
    return substrate in _ABSORPTION


def absorption(substrate):
    """Per-channel absorption factors for a substrate."""
    try:
        return _ABSORPTION[substrate]
    except KeyError:
        raise KeyError("unknown substrate: %r" % (substrate,))


def bleed(substrate):
    """Flat channel lift contributed by the cloth itself."""
    return _BLEED.get(substrate, 0.0)
