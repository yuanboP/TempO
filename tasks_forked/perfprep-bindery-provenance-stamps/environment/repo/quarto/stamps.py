"""Stamps pressed into the tail margin of a leaf."""

from dataclasses import dataclass

from .registry import seal_of
from .seal import short_seal


@dataclass(frozen=True)
class Stamp:
    """A provenance stamp for one leaf."""

    leaf_id: str
    gathering_id: str
    seal: str
    mark: str


def mark_for(leaf, seal):
    """The mark pressed into *leaf* for a gathering sealed as *seal*."""
    return "%s-%03d" % (seal[:8], leaf.position)


def stamp_text(volume, gathering_id):
    """The colophon line for one gathering of *volume*."""
    return "%s %s" % (gathering_id, short_seal(seal_of(volume, gathering_id)))
