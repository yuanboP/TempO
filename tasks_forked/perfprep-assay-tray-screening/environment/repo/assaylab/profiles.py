"""Instrument profiles and per-family baselines."""

from dataclasses import dataclass

FAMILY_OFFSET = {
    "lipid": 0.4,
    "protein": 1.1,
    "salt": -0.2,
    "sugar": 0.7,
}


@dataclass(frozen=True)
class Profile:
    """How finely a channel is swept when it is brought up."""

    name: str
    span: float = 40.0
    points: int = 480
    gain: float = 1.35


DEFAULT_PROFILE = Profile("standard")
FINE_PROFILE = Profile("fine", span=40.0, points=960, gain=1.35)


def offset_for(family):
    try:
        return FAMILY_OFFSET[family]
    except KeyError:
        raise KeyError("unknown reagent family: %r" % (family,))
