"""Loading a plan from the site configuration document."""

from .chutes import Chute
from .plan import SortPlan
from .rules import Diversion


def load_plan(document):
    """Build a :class:`SortPlan` from a plain configuration mapping."""
    chutes = [
        Chute(entry["code"], entry["mask"], entry.get("capacity", 0))
        for entry in document.get("chutes", [])
    ]
    diversions = [
        Diversion(entry["when"], entry["to_chute"], entry.get("reason", ""))
        for entry in document.get("diversions", [])
    ]
    return SortPlan(chutes, diversions)


def dump_plan(plan):
    """The mapping that would rebuild this plan."""
    return {
        "chutes": [
            {"code": c.code, "mask": c.mask, "capacity": c.capacity}
            for c in plan.chutes
        ],
        "diversions": [
            {"when": d.when, "to_chute": d.to_chute, "reason": d.reason}
            for d in plan.diversions
        ],
    }
