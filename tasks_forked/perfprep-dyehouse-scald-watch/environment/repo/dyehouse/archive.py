"""The mill's swatch archive.

The archive lives off the dye floor. Talking to it means an exchange: a
request goes over, an answer comes back.
"""

from dataclasses import dataclass


class UnknownShade(KeyError):
    """Raised when a shade code is not written up in the swatch book."""


@dataclass(frozen=True)
class Recipe:
    """One written-up shade: bath, dwell and the dyes that make it."""

    shade: str
    bath_c: int
    minutes: int
    dyes: tuple


class SwatchArchive:
    """A bound copy of the swatch book, kept off the floor."""

    def __init__(self, recipes):
        self._rows = {r.shade: r for r in recipes}
        self.exchanges = 0

    def fetch_recipe(self, shade):
        """Read one shade off the archive shelf."""
        self.exchanges += 1
        try:
            return self._rows[shade]
        except KeyError:
            raise UnknownShade(shade) from None

    def fetch_book(self):
        """Read the whole swatch book off the archive shelf."""
        self.exchanges += 1
        return dict(self._rows)

    def __len__(self):
        return len(self._rows)
