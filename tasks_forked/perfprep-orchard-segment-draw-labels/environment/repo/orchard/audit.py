"""One-off checks run against a whole block."""

import math

from . import hydraulics


def block_report(root, capacity):
    """Headline numbers for a block, taken in one go at the pump."""
    total = hydraulics.demand_of(root)
    return {
        "total_draw": total,
        "pulses": 1 if total <= capacity else int(math.ceil(total / capacity)),
        "nodes": sum(1 for _ in root.walk()),
    }


def worst_offenders(root, limit=3):
    draws = hydraulics.survey(root)
    return hydraulics.heaviest(draws, limit)
