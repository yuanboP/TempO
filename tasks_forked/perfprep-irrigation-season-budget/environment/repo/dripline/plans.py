"""Compiled plans, keyed by the source revision they came from."""

from typing import Dict, Tuple

from .model import SchedulePlan
from .parser import parse_schedule

_PLANS: Dict[Tuple[str, int], SchedulePlan] = {}


def plan_for(source) -> SchedulePlan:
    """The compiled plan for *source*."""
    key = source.key()
    plan = _PLANS.get(key)
    if plan is None:
        plan = parse_schedule(source.text)
        _PLANS[key] = plan
    return plan


def forget(source) -> None:
    _PLANS.pop(source.key(), None)


def clear_plans() -> None:
    _PLANS.clear()


def cached_keys():
    return sorted(_PLANS)
