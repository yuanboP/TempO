"""Fixture colour profiles that ship with the console."""

import math
from dataclasses import dataclass

from .errors import UnknownProfile


@dataclass(frozen=True)
class Profile:
    name: str
    gain: float
    curves: tuple


def _curve(seed, n=64):
    return tuple(round(0.5 + 0.5 * math.sin((seed + k) * 0.19), 6) for k in range(n))


PROFILES = {
    "tungsten-halogen": Profile("tungsten-halogen", 1.0, (_curve(1), _curve(7), _curve(13))),
    "led-array": Profile("led-array", 1.35, (_curve(3), _curve(11), _curve(23))),
    "arc-follow": Profile("arc-follow", 0.82, (_curve(5), _curve(17), _curve(29))),
}


def load_profile(name):
    try:
        return PROFILES[name]
    except KeyError:
        raise UnknownProfile(name) from None


def profile_names():
    return sorted(PROFILES)
