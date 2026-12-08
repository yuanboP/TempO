"""Bottle records as they come off an import sheet."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Bottle:
    """One physical bottle sitting in one slot."""

    tag: str
    rack: str
    position: int
    region: str
    commune: str
    vintage: int | None = None
    format_ml: int = 750


def parse_row(row):
    """Build a :class:`Bottle` from one row of an import sheet.

    ``row`` is a mapping with string values; blank cells are tolerated for the
    optional columns.
    """
    vintage = row.get("vintage", "").strip()
    fmt = row.get("format_ml", "").strip()
    return Bottle(
        tag=row["tag"].strip(),
        rack=row["rack"].strip().upper(),
        position=int(row["position"]),
        region=row["region"].strip(),
        commune=row.get("commune", "").strip(),
        vintage=int(vintage) if vintage else None,
        format_ml=int(fmt) if fmt else 750,
    )


def slot_of(bottle):
    """Physical slot label, e.g. ``"B07"``."""
    return "%s%02d" % (bottle.rack, bottle.position)
