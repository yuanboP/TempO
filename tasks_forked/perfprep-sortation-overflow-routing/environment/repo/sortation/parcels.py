"""Parcels and manifest parsing."""

from collections import namedtuple

Parcel = namedtuple("Parcel", "code weight_g priority")

__all__ = ["Parcel", "parse_manifest", "ManifestError"]


class ManifestError(ValueError):
    """Raised when a manifest line is malformed."""


def parse_manifest(lines):
    """Parse ``code,weight,priority`` lines into :class:`Parcel` objects."""
    parcels = []
    for number, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        fields = [f.strip() for f in line.split(",")]
        if len(fields) != 3:
            raise ManifestError("line %d: expected 3 fields" % number)
        code, weight, priority = fields
        if not code:
            raise ManifestError("line %d: empty code" % number)
        try:
            parcels.append(Parcel(code, int(weight), int(priority)))
        except ValueError:
            raise ManifestError("line %d: weight and priority must be integers" % number)
    return parcels
