"""Text rendering of a woven cloth."""

from .compile import build_plan


def render_grid(draft, up="#", down="."):
    """One string per pick, showing which warp ends ride over the weft."""
    plan = build_plan(draft)
    rows = []
    for pick in range(draft.pick_count):
        rows.append("".join(up if v else down for v in plan.shed_at(pick)))
    return rows


def render_lifts(draft):
    """The raised shafts of every pick, in weaving order."""
    plan = build_plan(draft)
    return [plan.lift_at(pick) for pick in range(draft.pick_count)]


def render_selvages(draft):
    """The shuttle side of every pick, in weaving order."""
    plan = build_plan(draft)
    return [plan.selvage_at(pick) for pick in range(draft.pick_count)]
