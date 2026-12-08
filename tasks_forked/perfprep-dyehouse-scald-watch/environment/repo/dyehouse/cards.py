"""Lot cards: the paper that follows a batch of cloth around the shed."""

from dataclasses import dataclass


@dataclass(frozen=True)
class LotCard:
    """A batch booked onto a machine for a given day."""

    lot: str
    shade: str
    kilos: float
    day: str
