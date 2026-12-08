"""Turning readings into a watering plan."""

from .registry import REGISTRY, RulesetRegistry
from .rules import evaluate


class Order:
    """One instruction for one zone in one cycle."""

    __slots__ = ("zone_id", "action", "minutes")

    def __init__(self, zone_id, action, minutes):
        self.zone_id = zone_id
        self.action = action
        self.minutes = minutes

    def __repr__(self):
        return "Order(%r, %r, %d)" % (self.zone_id, self.action, self.minutes)


class Scheduler:
    """Plans cycles for a set of zones."""

    def __init__(self, registry=None):
        self._rules = registry if registry is not None else RulesetRegistry()

    def plan_cycle(self, zones, readings):
        orders = []
        for zone in zones:
            ruleset = self._rules.acquire(zone.rule_source)
            _, action, minutes = evaluate(ruleset, readings[zone.zone_id])
            orders.append(Order(zone.zone_id, action, minutes))
        return orders

    def run_minutes(self, zones, readings):
        total = 0
        for zone in zones:
            ruleset = self._rules.acquire(zone.rule_source)
            _, action, minutes = evaluate(ruleset, readings[zone.zone_id])
            if action == "water":
                total += minutes
        return total

    def stagger(self, zones, readings, lanes):
        orders = self.plan_cycle(zones, readings)
        watering = [order for order in orders if order.action == "water"]
        watering.sort(key=lambda order: (-order.minutes, order.zone_id))
        buckets = [[] for _ in range(max(1, lanes))]
        for position, order in enumerate(watering):
            buckets[position % len(buckets)].append(order)
        return buckets


def summarise_demand(zones, readings, registry=None):
    """Total run time per ruleset across *zones*."""
    registry = registry if registry is not None else REGISTRY
    demand = {}
    for zone in zones:
        ruleset = registry.acquire(zone.rule_source)
        _, action, minutes = evaluate(ruleset, readings[zone.zone_id])
        if action == "water":
            demand[zone.rule_source] = demand.get(zone.rule_source, 0) + minutes
    return demand


def zones_on_hold(zones, readings, registry=None):
    """Ids of the zones that will not be watered this cycle."""
    registry = registry if registry is not None else REGISTRY
    held = []
    for zone in zones:
        ruleset = registry.acquire(zone.rule_source)
        _, action, _ = evaluate(ruleset, readings[zone.zone_id])
        if action != "water":
            held.append(zone.zone_id)
    return held


def wettest_first(zones, readings, registry=None):
    """Zone ids ordered by how much water they are about to get."""
    registry = registry if registry is not None else REGISTRY
    scored = []
    for zone in zones:
        ruleset = registry.acquire(zone.rule_source)
        _, action, minutes = evaluate(ruleset, readings[zone.zone_id])
        scored.append((minutes if action == "water" else 0, zone.zone_id))
    scored.sort(key=lambda pair: (-pair[0], pair[1]))
    return [zone_id for _, zone_id in scored]
