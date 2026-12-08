"""A job case: drawers of sorts and the live width of each glyph."""

from __future__ import annotations

STYLES = ("roman", "italic", "smallcaps", "display")

_STYLE_SCALE = {
    "roman": 1.0,
    "italic": 0.94,
    "smallcaps": 0.88,
    "display": 1.12,
}

# Widths in eighteenth-em units (18 units = 1 em).
_LOWER = {
    "a": 10,
    "b": 11,
    "c": 9,
    "d": 11,
    "e": 10,
    "f": 7,
    "g": 10,
    "h": 11,
    "i": 5,
    "j": 6,
    "k": 11,
    "l": 5,
    "m": 18,
    "n": 11,
    "o": 10,
    "p": 11,
    "q": 11,
    "r": 8,
    "s": 8,
    "t": 7,
    "u": 11,
    "v": 10,
    "w": 14,
    "x": 10,
    "y": 10,
    "z": 9,
}
_PUNCT = {
    " ": 6,
    ".": 5,
    ",": 5,
    ":": 5,
    ";": 5,
    "!": 6,
    "?": 9,
    "-": 6,
    "'": 4,
    '"': 8,
    "(": 6,
    ")": 6,
    "/": 6,
    "&": 12,
    "—": 18,
    "–": 10,
    "“": 8,
    "”": 8,
    "‘": 4,
    "’": 4,
}


def unit_widths():
    table = dict(_LOWER)
    table.update({glyph.upper(): min(18, units + 3) for glyph, units in _LOWER.items()})
    table.update({str(digit): 10 for digit in range(10)})
    table.update(_PUNCT)
    return table


UNIT_WIDTHS = unit_widths()


class Sort:
    __slots__ = ("glyph", "style", "unit_width")

    def __init__(self, glyph, style, unit_width):
        self.glyph = glyph
        self.style = style
        self.unit_width = unit_width


class TypeCase:
    """An English job case cut with four style drawers."""

    def __init__(self, name="english-job", em_pts=12, copies=8):
        self.name = name
        self.em_pts = em_pts
        self.copies = copies
        self._drawers = self._cut_drawers()

    def _cut_drawers(self):
        drawers = {}
        for style in STYLES:
            scale = _STYLE_SCALE[style]
            drawer = {}
            for glyph, units in UNIT_WIDTHS.items():
                drawer[glyph] = [
                    Sort(glyph, style, units * scale) for _ in range(self.copies)
                ]
            drawers[style] = drawer
        return drawers

    def styles(self):
        return STYLES

    def glyphs(self, style):
        return tuple(self._drawers[style].keys())

    def sorts(self, style, glyph):
        return self._drawers[style][glyph]

    def width_pts(self, glyph, style):
        drawer = self._drawers.get(style) or self._drawers["roman"]
        sorts = drawer.get(glyph)
        if not sorts:
            return self.em_pts * 0.5
        return sorts[0].unit_width * (self.em_pts / 18.0)

    def text_width_pts(self, text, style):
        return sum(self.width_pts(glyph, style) for glyph in text)


def tabulate_widths(case):
    """Snapshot every drawer into a style -> glyph -> points table."""
    table = {}
    em = case.em_pts / 18.0
    for style in case.styles():
        row = {}
        for glyph in case.glyphs(style):
            sorts = case.sorts(style, glyph)
            acc = 0.0
            for sort in sorts:
                acc += sort.unit_width * em
            row[glyph] = acc / len(sorts)
        table[style] = row
    return table
