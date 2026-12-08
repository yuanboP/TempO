
"""Proofing a run before it is set."""

from .font import cast_font


def cast(runs):
    """A font for these runs alone."""
    return cast_font(runs, "proof")


def coded(font, run):
    """A run, in the codes a font assigns it."""
    return [font.code(glyph) for glyph in run]


def missing(font, run):
    """Which glyphs of a run a font does not carry, in first-seen order."""
    out = []
    for glyph in run:
        if not font.carries(glyph) and glyph not in out:
            out.append(glyph)
    return out
