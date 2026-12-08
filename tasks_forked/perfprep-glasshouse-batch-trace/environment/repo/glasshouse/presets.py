"""The rule book the nursery ships with."""

from .rules import Rule, RuleBook

HOUSE_RULES = (
    Rule(
        "vent-warm",
        "bay.* {warm,hot} !vented",
        "vents",
        "open",
        samples=[("bay.3", "warm"), ("BAY.7", " hot ")],
    ),
    Rule(
        "mist-dry",
        "bay.* dry",
        "misters",
        "pulse",
        samples=[("bay.1", "dry")],
    ),
    Rule(
        "shade-bright",
        "bay.{1,2,3} bright",
        "shades",
        "draw",
        samples=[("bay.2", "bright")],
    ),
    Rule(
        "heat-cold",
        "bay.* cold !heating",
        "heaters",
        "raise",
        samples=[("bay.9", "cold")],
    ),
    Rule(
        "circulate-still",
        "bay.* still",
        "fans",
        "spin",
        samples=[("bay.4", "still")],
    ),
    Rule(
        "alarm-sensor",
        "sensor.fault",
        "alarms",
        "raise",
        samples=[("sensor.fault",)],
    ),
    Rule(
        "log-everything",
        "bay.*",
        "journal",
        "append",
        samples=[("bay.5",)],
    ),
)


def house_book():
    """A fresh :class:`~glasshouse.rules.RuleBook` holding the shipped rules."""
    return RuleBook(HOUSE_RULES)
