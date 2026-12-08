"""Quoting a reading against the published catalog."""

from dataclasses import dataclass

from .cabinet import open_cabinet


@dataclass(frozen=True)
class Quote:
    plan_id: str
    kwh: int
    band: str
    charge: int


def quote(plan_id, kwh):
    """Quote a reading of kwh on plan_id against the published catalog."""
    table = open_cabinet().compiled(plan_id)
    return Quote(plan_id, kwh, table.band_for(kwh), table.charge(kwh))
