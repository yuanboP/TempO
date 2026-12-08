"""Local copy of the catalogue manifest."""


class ManifestView:
    """A read-only view over a manifest mapping."""

    def __init__(self, entries):
        self._entries = entries

    def get(self, code):
        """Return the record filed under ``code``, or ``None``."""
        return self._entries.get(code)

    def codes(self):
        return sorted(self._entries)

    def __contains__(self, code):
        return code in self._entries

    def __len__(self):
        return len(self._entries)

    def __iter__(self):
        for code in sorted(self._entries):
            yield self._entries[code]


class CatalogueMirror:
    """Holds a manifest taken from a :class:`~grovekeep.registry.CatalogueLink`."""

    def __init__(self):
        self._entries = {}
        self.generation = 0

    def sync(self, link):
        """Take a fresh manifest from ``link``."""
        self._entries = dict(link.pull_manifest())
        self.generation += 1
        return self.generation

    def snapshot(self):
        """Return a :class:`ManifestView` over the held manifest."""
        return ManifestView(self._entries)

    def is_empty(self):
        return not self._entries
