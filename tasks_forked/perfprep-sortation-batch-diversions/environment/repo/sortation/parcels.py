"""Parcels as they come off the induction line."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Parcel:
    id: str
    destination: str
    weight_g: int = 0


def from_scan(record):
    """Build a parcel from a barcode scanner record."""
    return Parcel(
        id=str(record["id"]),
        destination=str(record["destination"]),
        weight_g=int(record.get("weight_g", 0)),
    )
