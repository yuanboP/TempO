"""Skeins as they come off the winder."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Skein:
    id: str
    fibre: str
    grams: float

    def label(self):
        return "{} ({}, {:g}g)".format(self.id, self.fibre, self.grams)


def lot(prefix, fibre, grams, count):
    """A run of identically wound skeins, numbered from 1."""
    return [
        Skein("{}-{:03d}".format(prefix, n), fibre, grams)
        for n in range(1, count + 1)
    ]
