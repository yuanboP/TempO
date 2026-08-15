
"""The loader."""

from .walk import descend


class MissingKey(KeyError):
    """Raised when a dotted key is not present."""


class Config:
    """A nested document and the flat key table built from it."""

    def __init__(self, document):
        self.document = document
        self._flat = dict(descend(document))

    def get(self, dotted):
        """The value at a dotted key."""
        try:
            return self._flat[dotted]
        except KeyError:
            raise MissingKey(dotted) from None

    def has(self, dotted):
        return dotted in self._flat

    def keys(self):
        """Every dotted key, in document order."""
        return list(self._flat)

    def items(self):
        """Every dotted key with its value, in document order."""
        return list(self._flat.items())

    def __len__(self):
        return len(self._flat)


def load(document):
    """Load a parsed document."""
    return Config(document)
