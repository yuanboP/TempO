"""Fare table and route book for the municipal crossings."""

from ferrysheet.errors import Refusal

FARES = {
    "adult": 240,
    "child": 120,
    "elder": 160,
    "infant": 0,
}

CYCLE_SUPPLEMENT = 80

ROUTES = (
    "harbour-isle",
    "isle-harbour",
    "harbour-croft",
    "croft-harbour",
)


def fare_for(fare_class):
    if fare_class not in FARES:
        raise Refusal("unknown fare class: %s" % fare_class)
    return FARES[fare_class]


def known_route(route):
    return route in ROUTES


def with_cycle(fare_class):
    return fare_for(fare_class) + CYCLE_SUPPLEMENT
