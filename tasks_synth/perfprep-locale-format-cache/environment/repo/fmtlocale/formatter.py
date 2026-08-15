
"""Formatters held across many values."""

from .patterns import compile_pattern


class Formatter:
    """The formatters a locale needs, worked out as they are asked for."""

    def __init__(self, locale):
        self.locale = locale
        self._by_kind = {}

    def of(self, kind):
        formatter = self._by_kind.get(kind)
        if formatter is None:
            formatter = compile_pattern(self.locale, kind)
            self._by_kind[kind] = formatter
        return formatter

    def apply(self, kind, value):
        return self.of(kind)(value)

    def kinds(self):
        return list(self._by_kind)
