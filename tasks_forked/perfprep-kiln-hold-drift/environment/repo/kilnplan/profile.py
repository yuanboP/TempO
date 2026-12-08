"""Kiln geometry: the shelves, the elements and the wall they sit in."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Shelf:
    id: str
    mass: float
    height_mm: float


@dataclass(frozen=True)
class Element:
    id: str
    watts: float
    height_mm: float


@dataclass(frozen=True)
class KilnProfile:
    name: str
    wall_mass: float
    shelves: tuple
    elements: tuple

    def shelf_ids(self):
        return [shelf.id for shelf in self.shelves]

    def element_ids(self):
        return [element.id for element in self.elements]

    def total_mass(self):
        return self.wall_mass + sum(shelf.mass for shelf in self.shelves)


def load_profile(doc):
    """Build a :class:`KilnProfile` from a plain mapping."""
    return KilnProfile(
        name=doc["name"],
        wall_mass=float(doc["wall_mass"]),
        shelves=tuple(
            Shelf(s["id"], float(s["mass"]), float(s["height_mm"]))
            for s in doc["shelves"]
        ),
        elements=tuple(
            Element(e["id"], float(e["watts"]), float(e["height_mm"]))
            for e in doc["elements"]
        ),
    )
