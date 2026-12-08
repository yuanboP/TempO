"""Single-pick lookups, for inspecting a draft at the loom."""

from .compile import build_plan


def lift_row(draft, pick):
    """The shafts raised for a single *pick* of *draft*."""
    return build_plan(draft).lift_at(pick)


def shed_row(draft, pick):
    """The shed for a single *pick* of *draft*, one boolean per warp end."""
    return build_plan(draft).shed_at(pick)


def float_row(draft, pick):
    """The longest float in a single *pick* of *draft*."""
    return build_plan(draft).float_at(pick)


def selvage_row(draft, pick):
    """The shuttle side for a single *pick* of *draft*."""
    return build_plan(draft).selvage_at(pick)
