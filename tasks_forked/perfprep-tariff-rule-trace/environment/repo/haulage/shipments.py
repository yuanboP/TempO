"""Shipment records."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Shipment:
    """A booked movement waiting to be rated."""

    reference: str
    origin: str
    destination: str
    service: str
    weight_kg: float
