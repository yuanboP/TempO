"""Operator facing summaries of a schedule."""

from typing import Dict, List

from .hardware import flow_lpm
from .model import DAY_ORDER
from .plans import plan_for


def valve_summary(source) -> Dict[str, int]:
    """Weekly open minutes per zone."""
    plan = plan_for(source)
    return {zone_id: zone.total_minutes() for zone_id, zone in plan.zones.items()}


def day_sheet(source, day: str) -> List[str]:
    """Human readable run sheet for *day*."""
    plan = plan_for(source)
    return [
        "%s  %s  %dm" % (w.clock(), w.zone, w.minutes) for w in plan.windows_on(day)
    ]


def busiest_day(source) -> str:
    """The weekday with the most open minutes across all zones."""
    plan = plan_for(source)
    totals = {
        day: sum(w.minutes for w in plan.windows if w.day == day) for day in DAY_ORDER
    }
    return max(DAY_ORDER, key=lambda day: (totals[day], -DAY_ORDER.index(day)))


def pulse_counts(source) -> Dict[str, int]:
    """How many separate pulses each zone runs in a week."""
    plan = plan_for(source)
    return {zone_id: len(zone.windows) for zone_id, zone in plan.zones.items()}


def litres_on(source, day: str) -> float:
    """Litres delivered across the whole system on *day*."""
    plan = plan_for(source)
    total = sum(w.minutes * flow_lpm(w.zone) for w in plan.windows if w.day == day)
    return round(total, 2)
