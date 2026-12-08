"""Shaft relabelings that leave a threading describing the same cloth.

A loom does not care which physical shaft carries which warp end, so two
threadings that differ only by sliding every shaft number along the loom -- or
by reading the loom from the far side -- weave identical cloth.  The atlas
below enumerates those relabelings for every loom width up to the one asked
for, so a threading can be rewritten into whichever of its equivalents sorts
first.
"""


def _relabeling(width, shift, step):
    return tuple((step * i + shift) % width for i in range(width))


def build_symmetry_atlas(width):
    """Relabelings available on a loom of ``width`` shafts, and narrower."""
    if width < 1:
        raise ValueError("a loom has at least one shaft")
    atlas = {}
    for w in range(1, width + 1):
        maps = set()
        for step in (1, -1):
            for shift in range(w):
                maps.add(_relabeling(w, shift, step))
        atlas[w] = tuple(sorted(maps))
    return atlas
