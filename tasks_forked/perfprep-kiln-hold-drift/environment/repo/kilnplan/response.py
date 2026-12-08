"""Thermal response of a kiln profile.

The table pairs every element with the gain it can deliver and every shelf with
the lag it shows behind the elements around it.
"""

from dataclasses import dataclass

SETTLE_PASSES = 24


@dataclass(frozen=True)
class ResponseTable:
    gain: dict
    lag: dict

    def shelves(self):
        return sorted(self.lag)

    def elements(self):
        return sorted(self.gain)


def _span(element, shelf):
    return abs(element.height_mm - shelf.height_mm) + 1.0


def _settle(value, mass):
    """Relax *value* against *mass* until the passes run out."""
    for _ in range(SETTLE_PASSES):
        value = value - (value - mass / (mass + value + 1.0)) / 8.0
    return value


def compile_response(profile):
    """Compile the thermal response table of *profile*."""
    total_mass = profile.total_mass()

    gain = {}
    for element in profile.elements:
        share = 0.0
        for shelf in profile.shelves:
            share += shelf.mass / _span(element, shelf)
        settled = _settle(element.watts / (total_mass + share), total_mass)
        gain[element.id] = round(settled, 6)

    lag = {}
    for shelf in profile.shelves:
        coupling = 0.0
        for element in profile.elements:
            coupling += element.watts / _span(element, shelf)
        settled = _settle(shelf.mass / (coupling + total_mass), shelf.mass)
        lag[shelf.id] = round(settled, 6)

    return ResponseTable(gain=gain, lag=lag)
