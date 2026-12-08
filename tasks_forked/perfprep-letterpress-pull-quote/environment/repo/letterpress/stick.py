"""The composing stick holds one line while type is set."""

from __future__ import annotations

from letterpress import case as case_mod
from letterpress.slug import Slug


class ComposingStick:
    def __init__(self, type_case, measure_pts):
        self.case = type_case
        self.measure_pts = measure_pts
        self.table = case_mod.tabulate_widths(type_case)
        self.style = "roman"
        self._glyphs = []

    def reseat(self, type_case, measure_pts):
        if type_case is not self.case:
            self.case = type_case
            self.table = case_mod.tabulate_widths(type_case)
        self.measure_pts = measure_pts
        self.style = "roman"
        self._glyphs = []

    def clear(self):
        self.style = "roman"
        self._glyphs = []

    def set_style(self, style):
        self.style = style
        self._glyphs = []

    def compose(self, text):
        self._glyphs = list(text)

    def width_pts(self):
        row = self.table[self.style]
        fallback = self.case.em_pts * 0.5
        return sum(row.get(glyph, fallback) for glyph in self._glyphs)

    def cast_slug(self):
        slug = Slug(
            text="".join(self._glyphs),
            style=self.style,
            width_pts=self.width_pts(),
            measure_pts=self.measure_pts,
        )
        self._glyphs = []
        return slug
