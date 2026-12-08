# Standing catalogue of house panels and the estimates desk.

from .beds import SHOP_POOL
from .geometry import Glyph, Panel
from .raster import coverage_of, rasterize_onto

HOUSE_SIZES = {
    "yard": (48, 24),
    "window": (36, 18),
    "door": (24, 30),
}


def house_panel(name, size_key, glyphs):
    width, height = HOUSE_SIZES[size_key]
    return Panel(name, width, height, glyphs)


def vinyl_estimate(panel):
    # Square cells of vinyl a single panel consumes.
    with SHOP_POOL.borrow(panel.width, panel.height) as bed:
        return rasterize_onto(panel, bed)


def estimate_table(panels):
    rows = []
    for panel in panels:
        with SHOP_POOL.borrow(panel.width, panel.height) as bed:
            marked = rasterize_onto(panel, bed)
        rows.append((panel.name, marked, coverage_of(marked, panel)))
    return rows


def block_letters(text, height=6):
    # Lay a word out as evenly spaced solid blocks.
    glyphs = []
    x = 1
    for character in text:
        if character == " ":
            x += 3
            continue
        glyphs.append(Glyph(character, x, 1, 4, height))
        x += 6
    return glyphs
