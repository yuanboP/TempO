"""Costing a cutting run in metres of cloth and minutes of table time."""

from . import layout

TABLE_SECONDS_PER_ROW = 45


def order_metres(catalog, order):
    """Cloth drawn off the bolt for one order, in metres."""
    pattern = catalog.require(order.pattern_key)
    plan = layout.plan_for(pattern)
    return plan.total_length_mm * order.bolts / 1000.0


def run_metres(catalog, run):
    total = 0.0
    for order in run.orders:
        pattern = catalog.require(order.pattern_key)
        plan = layout.plan_for(pattern)
        total += plan.total_length_mm * order.bolts / 1000.0
    return total


def table_minutes(catalog, run):
    """Rough table time for the whole run, in minutes."""
    seconds = 0
    for order in run.orders:
        pattern = catalog.require(order.pattern_key)
        plan = layout.plan_for(pattern)
        rows = sum(strip.rows for strip in plan.strips)
        seconds += rows * order.bolts * TABLE_SECONDS_PER_ROW
    return seconds / 60.0


def cost_by_pattern(catalog, run, rate_per_metre):
    """Cloth spend for the run, gathered under each pattern key."""
    spend = {}
    for order in run.orders:
        pattern = catalog.require(order.pattern_key)
        plan = layout.plan_for(pattern)
        metres = plan.total_length_mm * order.bolts / 1000.0
        spend[order.pattern_key] = spend.get(order.pattern_key, 0.0) + metres * rate_per_metre
    return spend
