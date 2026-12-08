"""Checks a supervisor runs against a plan before a shift."""

from .masks import most_specific


def unreachable_chutes(plan, sample_destinations):
    """Chutes that none of the sample destinations would ever reach."""
    live = set()
    for destination in sample_destinations:
        for chute in plan.chutes:
            if chute.accepts(destination):
                live.add(chute.code)
                break
    return [chute.code for chute in plan.chutes if chute.code not in live]

def shadowed_chutes(plan, sample_destinations):
    """Chutes that accept a destination but never win it."""
    shadowed = set()
    for destination in sample_destinations:
        accepting = [c for c in plan.chutes if c.accepts(destination)]
        for chute in accepting[1:]:
            shadowed.add(chute.code)
    return [chute.code for chute in plan.chutes if chute.code in shadowed]


def narrowest_mask(plan):
    """The mask in the plan that pins down the most segments."""
    return most_specific([chute.mask for chute in plan.chutes])
