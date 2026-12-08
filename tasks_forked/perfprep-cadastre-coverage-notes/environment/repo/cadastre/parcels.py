"""Parcels as they arrive from the roll extract."""

from __future__ import annotations

from dataclasses import dataclass


class RollError(ValueError):
    """Raised when a roll line cannot be read."""


@dataclass(frozen=True)
class Parcel:
    code: str
    owner: str
    area_m2: int

    @property
    def sector(self) -> str:
        return self.code.split("-")[0]


def parse_parcel(line: str) -> Parcel:
    """Read one ``code|owner|area`` line from a roll extract."""
    fields = [f.strip() for f in line.split("|")]
    if len(fields) != 3:
        raise RollError("expected three fields, got %d: %r" % (len(fields), line))
    code, owner, area = fields
    if not code:
        raise RollError("missing parcel code in %r" % (line,))
    try:
        area_m2 = int(area)
    except ValueError:
        raise RollError("area is not a whole number in %r" % (line,)) from None
    return Parcel(code=code, owner=owner, area_m2=area_m2)


def load_roll(text: str) -> list[Parcel]:
    """Read a roll extract, skipping blanks and ``#`` comments."""
    parcels = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        parcels.append(parse_parcel(stripped))
    return parcels


def sectors(parcels) -> list[str]:
    seen = []
    for parcel in parcels:
        if parcel.sector not in seen:
            seen.append(parcel.sector)
    return sorted(seen)
