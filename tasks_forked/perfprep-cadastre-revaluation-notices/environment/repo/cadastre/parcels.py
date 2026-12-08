"""Parcel records as they appear on the valuation roll."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Parcel:
    pid: str
    address: str
    zone_code: str
    assessed_value: int
    area_m2: int

    def frontage_note(self):
        return "{0} ({1} m2)".format(self.address, self.area_m2)


def from_records(records):
    """Build parcels from a sequence of plain dicts."""
    return tuple(Parcel(**record) for record in records)


def by_pid(parcels):
    return {parcel.pid: parcel for parcel in parcels}
