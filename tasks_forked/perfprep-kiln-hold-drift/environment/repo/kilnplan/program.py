"""A firing program: an ordered run of segments over one profile."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Segment:
    label: str
    shelf: str
    element: str
    mode: str
    target_c: float
    hold_minutes: float


@dataclass(frozen=True)
class Program:
    name: str
    ambient_c: float
    segments: tuple

    def labels(self):
        return [segment.label for segment in self.segments]

    def shelves_used(self):
        seen = []
        for segment in self.segments:
            if segment.shelf not in seen:
                seen.append(segment.shelf)
        return seen
