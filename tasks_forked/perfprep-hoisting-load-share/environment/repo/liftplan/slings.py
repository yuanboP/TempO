"""Sling selection for a hooked crate."""

SLING_STEPS = (
    (500.0, "webbing-round"),
    (2000.0, "chain-2t"),
    (8000.0, "chain-8t"),
    (25000.0, "chain-25t"),
)


def sling_for(rollup, tag):
    """Pick the sling that will carry the crate stencilled ``tag``."""
    load = rollup.entry(tag).rolled_kg
    for limit, name in SLING_STEPS:
        if load <= limit:
            return name
    return "spreader-bar"


def sling_schedule(plan):
    """Sling choice for every crate in ``plan``, keyed by tag."""
    rollup = plan.rollup
    return {tag: sling_for(rollup, tag) for tag in rollup.tags()}


def sling_tally(plan):
    """How many of each sling the loft has to draw for ``plan``."""
    tally = {}
    for name in sling_schedule(plan).values():
        tally[name] = tally.get(name, 0) + 1
    return tally
