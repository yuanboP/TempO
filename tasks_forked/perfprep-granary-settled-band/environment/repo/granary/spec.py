"""Blend specifications as the grain committee writes them down."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Band:
    """One declared screen-grade band, e.g. ("mill", 62.0, 68.0)."""

    label: str
    low: float
    high: float

    def width(self):
        return self.high - self.low


@dataclass(frozen=True)
class BlendSpec:
    """A named, revisioned blend recipe.

    ``bands`` is the committee's raw declaration: unsorted, sometimes
    overlapping, sometimes reaching below ``floor``.
    """

    name: str
    revision: int
    bands: tuple
    floor: float = 0.0

    def key(self):
        return (self.name, self.revision)

    def declared_span(self):
        if not self.bands:
            return (0.0, 0.0)
        return (min(b.low for b in self.bands), max(b.high for b in self.bands))


def spec_from_rows(name, revision, rows, floor=0.0):
    """Build a spec from ``(label, low, high)`` rows."""
    bands = tuple(Band(str(r[0]), float(r[1]), float(r[2])) for r in rows)
    return BlendSpec(name=name, revision=revision, bands=bands, floor=float(floor))
