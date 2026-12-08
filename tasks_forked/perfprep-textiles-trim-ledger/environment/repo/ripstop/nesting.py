"""Nesting checks: does the run fit the bolts the shop actually has?"""

from . import layout


def widest_strip(catalog, pattern_key):
    pattern = catalog.require(pattern_key)
    plan = layout.plan_for(pattern)
    return max(plan.strips, key=lambda strip: strip.per_row)


def rows_per_bolt(catalog, pattern_key):
    pattern = catalog.require(pattern_key)
    plan = layout.plan_for(pattern)
    return sum(strip.rows for strip in plan.strips)


def bolts_short(catalog, run, stock_mm):
    """Pattern keys whose run demand exceeds the metres held in stock."""
    demand = {}
    for order in run.orders:
        pattern = catalog.require(order.pattern_key)
        plan = layout.plan_for(pattern)
        demand[order.pattern_key] = (
            demand.get(order.pattern_key, 0) + plan.total_length_mm * order.bolts
        )
    short = []
    for key in sorted(demand):
        if demand[key] > stock_mm.get(key, 0):
            short.append(key)
    return short


def fits(catalog, pattern_key, bolt_width_mm):
    """Would this pattern lay out on a bolt of a different width?"""
    pattern = catalog.require(pattern_key)
    plan = layout.plan_for(pattern)
    return bolt_width_mm >= plan.usable_mm + 2 * min(
        strip.per_row for strip in plan.strips
    )
