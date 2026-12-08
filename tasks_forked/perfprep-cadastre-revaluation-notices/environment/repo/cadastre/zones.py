"""Zoning rules and the ordered lookup they compile into."""

from dataclasses import dataclass

BAND_LETTERS = ("A", "B", "C", "D", "E", "F", "G")


@dataclass(frozen=True)
class ZoneRule:
    prefix: str
    multiplier: float
    ceilings: tuple


class ZoneTable:
    """The zoning schedule in force for a roll."""

    def __init__(self, rules):
        self.rules = tuple(rules)

    def __len__(self):
        return len(self.rules)

    def compiled(self):
        """Rules ordered so the longest matching prefix wins, with ceilings checked."""
        ordered = sorted(self.rules, key=lambda rule: (-len(rule.prefix), rule.prefix))
        for rule in ordered:
            if len(rule.ceilings) != len(BAND_LETTERS) - 1:
                raise ValueError("rule {0} has the wrong number of ceilings".format(rule.prefix))
            if list(rule.ceilings) != sorted(rule.ceilings):
                raise ValueError("rule {0} has unordered ceilings".format(rule.prefix))
        return tuple(ordered)

    def rule_for(self, zone_code, compiled=None):
        for rule in (compiled if compiled is not None else self.compiled()):
            if zone_code.startswith(rule.prefix):
                return rule
        raise KeyError(zone_code)


def band_letter(rule, assessed_value):
    """The band letter an assessed value falls in under one rule."""
    adjusted = assessed_value * rule.multiplier
    for letter, ceiling in zip(BAND_LETTERS, rule.ceilings):
        if adjusted <= ceiling:
            return letter
    return BAND_LETTERS[-1]
