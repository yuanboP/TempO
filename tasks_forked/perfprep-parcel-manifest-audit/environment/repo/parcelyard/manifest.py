"""Manifests: the pipe delimited files a truck arrives with."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Parcel:
    barcode: str
    address: str
    weight_g: int = 0


class ManifestError(ValueError):
    pass


def parse_manifest(text):
    """Read ``barcode|address|weight_g`` lines into parcels."""
    parcels = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 3:
            raise ManifestError("line %d: expected 3 fields, got %d" % (lineno, len(parts)))
        barcode, address, weight = parts
        if not barcode:
            raise ManifestError("line %d: missing barcode" % lineno)
        if not weight.isdigit():
            raise ManifestError("line %d: bad weight %r" % (lineno, weight))
        parcels.append(Parcel(barcode=barcode, address=address, weight_g=int(weight)))
    return parcels


def total_weight(parcels):
    return sum(p.weight_g for p in parcels)
