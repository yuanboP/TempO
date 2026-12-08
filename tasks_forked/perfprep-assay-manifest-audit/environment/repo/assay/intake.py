"""Reading manifests off the weighbridge export."""

from .models import Manifest, Parcel


def parse_assays(blob):
    readings = {}
    for chunk in blob.split(";"):
        chunk = chunk.strip()
        if not chunk:
            continue
        name, _, value = chunk.partition("=")
        readings[name.strip()] = float(value)
    return readings


def parcel_from_row(row):
    return Parcel(
        parcel_id=row["parcel_id"],
        grade_code=row["grade_code"],
        mass_kg=float(row["mass_kg"]),
        assays=parse_assays(row.get("assays", "")),
    )


def manifest_from_rows(reference, carrier, rows):
    return Manifest(
        reference=reference,
        carrier=carrier,
        parcels=[parcel_from_row(row) for row in rows],
    )
