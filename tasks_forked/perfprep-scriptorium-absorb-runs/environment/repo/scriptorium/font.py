
"""Fonts and their glyph dictionaries."""


class UnknownGlyph(KeyError):
    """Raised for a glyph a font has not been given."""


class Font:
    """The glyphs a font has been given, each with the code it was assigned."""

    def __init__(self, name="text"):
        self.name = name
        self.codes = {}
        self.glyphs = []

    def assign(self, glyph):
        """Assign a code to a glyph the font has not seen."""
        code = len(self.glyphs)
        self.codes[glyph] = code
        self.glyphs.append(glyph)
        return code

    def absorb(self, run):
        """Take in whatever glyphs of a run the font does not already carry."""
        for glyph in run:
            if glyph not in self.codes:
                self.assign(glyph)
        return self

    def code(self, glyph):
        try:
            return self.codes[glyph]
        except KeyError:
            raise UnknownGlyph(glyph) from None

    def carries(self, glyph):
        return glyph in self.codes

    def __len__(self):
        return len(self.glyphs)


def cast_font(runs, name="text"):
    """A font carrying every glyph of every run, in first-seen order."""
    font = Font(name)
    for run in runs:
        font.absorb(run)
    return font
