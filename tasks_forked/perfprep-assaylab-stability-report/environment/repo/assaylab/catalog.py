"""Reference profiles and sample records used across the lab."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    """One physical specimen presented to a bench."""

    ident: str
    material: str
    nominal: float
    raw: float


@dataclass(frozen=True)
class Profile:
    """A named measurement profile: reference standards plus material factors."""

    name: str
    standards: tuple
    factors: tuple

    def factor(self, material):
        for known, value in self.factors:
            if known == material:
                return value
        return 1.0


_PROFILES = {
    "alloy-a": Profile(
        "alloy-a",
        ((0.7, 1.3), (1.1, 0.9), (1.9, 1.7), (2.3, 0.6), (3.1, 1.1), (4.7, 0.8)),
        (("steel", 1.02), ("brass", 0.97), ("titanium", 1.11)),
    ),
    "alloy-b": Profile(
        "alloy-b",
        ((0.5, 1.1), (1.3, 1.4), (2.1, 0.7), (2.9, 1.2), (3.7, 0.9)),
        (("steel", 1.05), ("brass", 1.01), ("titanium", 0.94)),
    ),
    "polymer-c": Profile(
        "polymer-c",
        ((0.3, 0.8), (0.9, 1.6), (1.7, 1.0), (2.5, 1.3)),
        (("nylon", 0.99), ("resin", 1.07)),
    ),
}


def profile(name):
    """Return the profile registered under *name*."""
    try:
        return _PROFILES[name]
    except KeyError:
        raise KeyError("unknown profile: %s" % (name,))


def profile_names():
    return sorted(_PROFILES)
