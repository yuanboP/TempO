"""Channel profiles for a bench head."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    """A single detector channel as it was left by the last bench sweep."""

    name: str
    gain: float
    trim: float
    target: float
    anchors: tuple
    limits: tuple

    @property
    def low(self):
        return self.limits[0]

    @property
    def high(self):
        return self.limits[1]


def _anchors(seed, count):
    out = []
    value = float(seed)
    for step in range(count):
        value = value + 3.5 + (step % 4) * 1.25
        out.append(round(value, 3))
    return tuple(out)


CATALOG = (
    Profile(
        name="head-a",
        gain=1.07,
        trim=0.93,
        target=8.80,
        anchors=_anchors(12, 24),
        limits=(8.55, 9.05),
    ),
    Profile(
        name="head-b",
        gain=0.88,
        trim=1.04,
        target=8.72,
        anchors=_anchors(19, 20),
        limits=(8.50, 8.95),
    ),
    Profile(
        name="head-c",
        gain=1.21,
        trim=0.97,
        target=10.05,
        anchors=_anchors(7, 28),
        limits=(9.75, 10.40),
    ),
)


def load_profiles():
    """Return every channel profile the bench knows about."""
    return CATALOG


def profile_named(name):
    for profile in CATALOG:
        if profile.name == name:
            return profile
    raise KeyError(name)
