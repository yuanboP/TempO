"""Bottles and lots as they are written down in the cellar book."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Bottle:
    """A single bottle on a shelf."""

    code: str
    varietal: str
    vintage: int
    zone: str = "deep"


@dataclass(frozen=True)
class Lot:
    """A case bought as one purchase."""

    reference: str
    varietal: str
    vintage: int
    count: int
    zone: str = "deep"

    def bottles(self):
        return [
            Bottle(
                code="%s-%02d" % (self.reference, index + 1),
                varietal=self.varietal,
                vintage=self.vintage,
                zone=self.zone,
            )
            for index in range(self.count)
        ]


def years_stored(bottle, as_of):
    """How many full years *bottle* has been down, as of the year *as_of*."""
    return max(0, as_of - bottle.vintage)


def by_zone(bottles):
    """Group *bottles* by the zone they are shelved in."""
    grouped = {}
    for bottle in bottles:
        grouped.setdefault(bottle.zone, []).append(bottle)
    return grouped
