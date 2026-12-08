"""Gauge readings taken at a paddle already identified."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .plan import culvert_for_paddle, roster

if TYPE_CHECKING:
    from .paddles import Paddle
    from .yard import Yard


def gauge_at(yard: Yard, paddle: Paddle) -> int:
    """Still-water mark at a paddle: culvert reach plus present opening."""
    culvert = culvert_for_paddle(yard, paddle)
    return culvert.reach + paddle.opening


def log_reading(yard: Yard, paddle: Paddle) -> dict:
    culvert = culvert_for_paddle(yard, paddle)
    return {
        "culvert": culvert.name,
        "reach": culvert.reach,
        "opening": paddle.opening,
        "gauge": gauge_at(yard, paddle),
    }


def reach_sum(yard: Yard) -> int:
    """Sum of reaches of every culvert on the roster, once each."""
    seen = set()
    total = 0
    for paddle in roster(yard):
        culvert = culvert_for_paddle(yard, paddle)
        if culvert.name not in seen:
            seen.add(culvert.name)
            total += culvert.reach
    return total
