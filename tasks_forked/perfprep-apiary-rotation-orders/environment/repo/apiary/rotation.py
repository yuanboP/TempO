"""Comb rotation: deciding which combs come out and where the rest sit."""

from .matching import find_frame, normalise_tag
from .models import MoveOrder, RotationPlan

RETIRE_AGE = {"spring": 4, "summer": 5, "autumn": 3, "winter": 6}
DEFAULT_RETIRE_AGE = 4


def retire_age_for(season):
    """Seasons in the yard calendar tolerate different comb ages."""
    return RETIRE_AGE.get(season, DEFAULT_RETIRE_AGE)


def is_retirable(frame, season="spring"):
    return frame.comb_age >= retire_age_for(season)


def retirement_list(hive, season="spring"):
    """Mounted frames whose comb has aged out, oldest comb first."""
    aged = [frame for frame in hive.frames if is_retirable(frame, season)]
    return sort_by_comb_age(aged)


def sort_by_comb_age(frames):
    return sorted(frames, key=lambda frame: (-frame.comb_age, frame.position))


def rotation_note(hive, tag):
    """A one-line note about where a single frame sits today."""
    frame = find_frame(hive, tag)
    if frame is None:
        return "{}: not mounted".format(tag)
    return "{}: slot {}, season {}".format(frame.tag, frame.position,
                                           frame.comb_age + 1)


def free_slots(hive, upto=None):
    """Slot numbers below `upto` that no frame currently occupies."""
    if upto is None:
        upto = hive.slot_count()
    taken = {frame.position for frame in hive.frames}
    return [slot for slot in range(upto) if slot not in taken]


def _order(frame, request, status):
    """Build one order line for a request that resolved to `frame`."""
    return MoveOrder(
        tag=request.tag,
        status=status,
        target_position=request.target_position,
        from_position=None if frame is None else frame.position,
        comb_age=None if frame is None else frame.comb_age,
        reason=request.reason,
    )


def _summarise(orders):
    moved = sum(1 for order in orders if order.status == "move")
    untouched = sum(1 for order in orders if order.status == "settled")
    return RotationPlan(orders=orders, moved=moved, untouched=untouched)


def describe_plan(plan):
    return "{} moves, {} left alone, {} lines".format(
        plan.moved, plan.untouched, len(plan.orders))
