"""Reports over a whole draft."""

from .compile import build_plan


def summarize(draft):
    """Whole-cloth figures for *draft*."""
    plan = build_plan(draft)
    picks = draft.pick_count
    ups = [plan.warp_up_at(pick) for pick in range(picks)]
    floats = [plan.float_at(pick) for pick in range(picks)]
    return {
        "name": draft.name,
        "picks": picks,
        "ends": draft.end_count,
        "shafts": draft.shaft_count,
        "mean_warp_up": (sum(ups) / picks) if picks else 0.0,
        "max_float": max(floats) if floats else 0,
        "checksum": plan.checksum,
    }


def float_profile(draft):
    """The longest float of each pick, in weaving order."""
    plan = build_plan(draft)
    return [plan.float_at(pick) for pick in range(draft.pick_count)]


def balance(draft):
    """Warp-faced / weft-faced split, as a fraction of ends raised."""
    plan = build_plan(draft)
    picks = draft.pick_count
    if not picks or not draft.end_count:
        return 0.0
    raised = sum(plan.warp_up_at(pick) for pick in range(picks))
    return raised / (picks * draft.end_count)


def weft_tally(draft):
    """How many picks each weft colour accounts for."""
    tally = {}
    for pick in range(draft.pick_count):
        color = draft.weft_color(pick)
        tally[color] = tally.get(color, 0) + 1
    return tally
