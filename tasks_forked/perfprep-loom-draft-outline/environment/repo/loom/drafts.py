"""Drafts kept in the workshop catalogue."""

from .blocks import Band, Draft, Mirror, Motif, Repeat


def plain():
    """Two motifs side by side."""
    root = Band((Motif("ground", (1, 2, 3, 4)), Motif("pick", (2, 1))))
    return Draft("plain", root, 8, ("sample warp",))


def twill():
    """A short repeated twill with a mirrored border."""
    core = Repeat(Motif("twill", (1, 2, 3, 4)), 3)
    root = Band((Motif("selvage", (1, 1)), Mirror(core), Motif("selvage", (1, 1))))
    return Draft("twill", root, 40, ("four shaft",))


def medallion(rings):
    """A core wrapped in `rings` mirrored ribs."""
    node = Band((Motif("core", (1, 2, 3, 4, 3, 2)), Motif("pin", (5, 5))))
    for index in range(rings):
        rib = Motif("rib%d" % index, (index % 8 + 1, 2, 1))
        node = Mirror(Band((rib, Repeat(node, 2), rib)))
    return Draft("medallion%d" % rings, node, 96, ("workshop sampler",))


CATALOGUE = {
    "plain": plain,
    "twill": twill,
    "medallion": lambda: medallion(3),
}
