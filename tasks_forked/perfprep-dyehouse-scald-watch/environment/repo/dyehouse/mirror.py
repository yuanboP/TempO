"""A floor-side mirror of the swatch book."""


class RecipeMirror:
    """Holds the swatch book as it stood at the last refresh."""

    def __init__(self, archive):
        self._archive = archive
        self._book = None
        self.refreshes = 0

    def refresh(self):
        """Take a fresh copy of the swatch book."""
        self._book = self._archive.fetch_book()
        self.refreshes += 1
        return self._book

    def view(self):
        """The swatch book as a shade -> Recipe mapping."""
        if self._book is None:
            self.refresh()
        return self._book

    def shades(self):
        """Every shade code the mirror is holding, sorted."""
        return sorted(self.view())

    def __contains__(self, shade):
        return shade in self.view()
