"""Drives the valves for one day at a time."""

from typing import List, Tuple

from .hardware import MAX_CONCURRENT_VALVES
from .model import Window
from .plans import plan_for


def windows_for_day(source, day: str) -> List[Window]:
    """Every window that fires on *day*, earliest first."""
    return plan_for(source).windows_on(day)


def open_at(source, day: str, minute: int) -> List[str]:
    """Zone ids whose valves are open at *minute* on *day*."""
    plan = plan_for(source)
    return sorted(
        {w.zone for w in plan.windows if w.day == day and w.start <= minute < w.end}
    )


def overlaps(source, day: str) -> List[Tuple[str, str]]:
    """Pairs of zones scheduled to run at the same moment on *day*."""
    windows = plan_for(source).windows_on(day)
    clashes = []
    for index, first in enumerate(windows):
        for second in windows[index + 1 :]:
            if second.start < first.end and first.start < second.end:
                clashes.append(tuple(sorted((first.zone, second.zone))))
    return sorted(set(clashes))


def over_pressure(source, day: str) -> List[int]:
    """Minutes on *day* when more valves are open than the pump can feed."""
    plan = plan_for(source)
    hot = []
    for minute in range(0, 24 * 60):
        count = sum(
            1 for w in plan.windows if w.day == day and w.start <= minute < w.end
        )
        if count > MAX_CONCURRENT_VALVES:
            hot.append(minute)
    return hot


def run_order(source, day: str) -> List[str]:
    """Zone ids in the order their first window opens on *day*."""
    order = []
    for window in plan_for(source).windows_on(day):
        if window.zone not in order:
            order.append(window.zone)
    return order
