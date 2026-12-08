"""The published plan catalog."""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class Band:
    """One consumption band of a plan."""

    name: str
    upto: int
    rate: int


@dataclass(frozen=True)
class Plan:
    """A published retail plan."""

    plan_id: str
    label: str
    standing_charge: int
    ceiling: int
    bands: Tuple[Band, ...]


_PLANS = (
    Plan(
        "hearth",
        "Hearth Standard",
        1250,
        4000,
        (Band("base", 300, 1420), Band("mid", 1200, 1780), Band("peak", 4000, 2310)),
    ),
    Plan(
        "cinder",
        "Cinder Night Saver",
        980,
        4000,
        (Band("night", 500, 1105), Band("shoulder", 1800, 1960), Band("day", 4000, 2545)),
    ),
    Plan(
        "lantern",
        "Lantern Flat",
        1490,
        4000,
        (Band("flat", 2400, 1675), Band("excess", 4000, 2020)),
    ),
    Plan(
        "kettle",
        "Kettle Prepay",
        640,
        4000,
        (Band("prepay", 900, 1885), Band("prepay-high", 4000, 2115)),
    ),
)


def load_catalog():
    """Return the published catalog as a mapping of plan id to Plan."""
    return {plan.plan_id: plan for plan in _PLANS}


def plan_ids():
    return sorted(plan.plan_id for plan in _PLANS)
