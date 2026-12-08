
"""The paging path."""

from .font import Font


def set_pages(runs):
    """Set a document: one font, extended run by run, and the coded runs."""
    font = Font()
    pages = []
    for run in runs:
        font.absorb(run)
        pages.append([font.code(g) for g in run])
    return font, pages


def glyph_count(runs):
    """How many distinct glyphs a document needs."""
    font = Font()
    for run in runs:
        font.absorb(run)
    return len(font)
