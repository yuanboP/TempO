"""Seasonal work plans for the planted blocks."""

HEAVY_CHILL = 800


def spray_plan(session):
    """Return the dormant-season spray passes for each catalogued block."""
    view = session.mirror.snapshot()
    plan = []
    for block in sorted(session.blocks, key=lambda b: b.block_id):
        record = view.get(block.variety)
        if record is None:
            continue
        passes = 3 if record.chill_hours >= HEAVY_CHILL else 2
        plan.append(
            {
                "block": block.block_id,
                "variety": record.code,
                "passes": passes,
                "litres": passes * block.rows * 4,
            }
        )
    return plan


def thinning_order(session):
    """Return block ids in the order the thinning crew should walk them."""
    view = session.mirror.snapshot()
    ranked = []
    for block in session.blocks:
        record = view.get(block.variety)
        if record is None:
            continue
        ranked.append((-record.chill_hours, block.block_id))
    return [block_id for _, block_id in sorted(ranked)]
