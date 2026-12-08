"""Meter readings as they arrive from the field."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Reading:
    account: str
    plan_id: str
    kwh: int


def parse_readings(rows):
    """Parse "account,plan,kwh" rows into Reading objects."""
    out = []
    for row in rows:
        row = row.strip()
        if not row or row.startswith("#"):
            continue
        account, plan_id, kwh = row.split(",")
        out.append(Reading(account.strip(), plan_id.strip(), int(kwh)))
    return out


def accounts(readings):
    seen = []
    for reading in readings:
        if reading.account not in seen:
            seen.append(reading.account)
    return seen
