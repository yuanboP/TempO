"""Resolving which rules govern a given service class."""

from .rules import RuleSet


def ruleset_for(yard, service_class):
    """Return the rule set that governs *service_class* parcels at *yard*."""
    rules = tuple(yard.base_rules) + yard.rules_for_class(service_class)
    return RuleSet("%s:%s" % (yard.code, service_class), rules, yard.fallback_lane)


def declared_lanes(yard):
    """Every lane the yard can name, across all service classes."""
    lanes = {yard.fallback_lane}
    for rule in yard.base_rules:
        lanes.add(rule.lane)
    for bundle in yard.class_rules.values():
        for rule in bundle:
            lanes.add(rule.lane)
    return tuple(sorted(lanes))
