# Turning panels into marked beds.

from .beds import Bed


def rasterize_onto(panel, bed):
    # Mark every cell the panel's glyphs cover on an already dressed bed.
    if bed.width != panel.width or bed.height != panel.height:
        raise ValueError("bed %r does not fit panel %r" % (bed, panel))
    marked = 0
    cells = bed.cells
    for glyph in panel.glyphs:
        value = (ord(glyph.mark[0]) % 200) + 1
        for index in glyph.cells(panel.width, panel.height):
            if not cells[index]:
                marked += 1
            cells[index] = value
    bed.dressed_for = panel.name
    return marked


def rasterize(panel):
    # Mark a panel onto a bed of its own and hand the bed back.
    bed = Bed(panel.width, panel.height)
    rasterize_onto(panel, bed)
    return bed


def coverage_of(marked, panel):
    # Fraction of the panel that ends up under vinyl, to four places.
    total = panel.cell_count()
    if not total:
        return 0.0
    return round(float(marked) / float(total), 4)


def stroke_checksum(bed):
    # Cheap fingerprint of the marked bed, used by the job log.
    acc = 0
    for index, value in enumerate(bed.cells):
        if value:
            acc = (acc * 131 + bed.head_position(index) + value) % 1000000007
    return acc
