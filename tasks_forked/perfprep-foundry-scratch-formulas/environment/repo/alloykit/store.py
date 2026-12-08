"""Where written formulas live between revisions."""

import hashlib


class MissingFormula(KeyError):
    """No formula is filed under that name."""


class FormulaStore:
    """An in-memory shelf of formula sources, each with a revision stamp.

    The stamp changes whenever the source does, so anything keyed on
    ``(name, stamp)`` follows the formula through its edits.
    """

    def __init__(self, sources=None):
        self._sources = {}
        if sources:
            for name, text in sources.items():
                self.write(name, text)

    def __contains__(self, name):
        return name in self._sources

    def __len__(self):
        return len(self._sources)

    def names(self):
        return sorted(self._sources)

    def write(self, name, text):
        self._sources[name] = text
        return self.stamp(name)

    def source(self, name):
        try:
            return self._sources[name]
        except KeyError:
            raise MissingFormula(name)

    def stamp(self, name):
        text = self.source(name)
        return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]

    def read(self, name):
        """Return ``(source, stamp)`` for ``name``."""
        text = self.source(name)
        return text, hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]
