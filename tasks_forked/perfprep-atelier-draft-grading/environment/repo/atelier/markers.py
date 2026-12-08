"""Marker planning: how much cloth a run of a block asks for."""

from .blocks import intern
from .grading import grade_run

CLOTH_WIDTH = 150.0
WASTE = 0.06


def _length_for(points):
    span = points["chest"] + points["back"] + points["sleeve"]
    return round(span / CLOTH_WIDTH * (1.0 + WASTE), 3)


def plan_marker(block_id, sizes=None):
    """Cloth length, in metres, for each size of a registered block."""
    rows = grade_run(block_id, sizes)
    plan = []
    for row in rows:
        plan.append({"size": row["size"], "metres": _length_for(row["points"])})
    return plan


def plan_submission(payload, sizes=None):
    """Cloth length for a block sent in by an outside workroom."""
    return plan_marker(intern(payload), sizes)


def total_metres(plan):
    """The whole marker, summed."""
    return round(sum(entry["metres"] for entry in plan), 3)
