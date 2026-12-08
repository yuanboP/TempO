"""Firing profiles: the declarative side of a kiln schedule."""

from dataclasses import dataclass

AMBIENT_C = 20.0


@dataclass(frozen=True)
class Segment:
    """One ramp-then-hold leg of a firing schedule."""

    target_c: float
    rate_c_per_hour: float
    hold_min: int = 0

    def __post_init__(self):
        if self.rate_c_per_hour <= 0:
            raise ValueError("rate_c_per_hour must be positive")
        if self.hold_min < 0:
            raise ValueError("hold_min must not be negative")


@dataclass(frozen=True)
class Profile:
    """A named firing schedule, start to cone."""

    name: str
    segments: tuple

    def __post_init__(self):
        if not self.segments:
            raise ValueError("a profile needs at least one segment")


def parse_profile(name, text):
    """Parse the shop's one-line-per-segment profile notation.

    Each line is ``target/rate/hold``, e.g. ``600/120/0``.
    """
    segments = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split("/")
        if len(parts) != 3:
            raise ValueError("profile %s line %d: expected target/rate/hold" % (name, lineno))
        try:
            target, rate, hold = float(parts[0]), float(parts[1]), int(parts[2])
        except ValueError:
            raise ValueError("profile %s line %d: bad number" % (name, lineno))
        segments.append(Segment(target_c=target, rate_c_per_hour=rate, hold_min=hold))
    return Profile(name=name, segments=tuple(segments))


STOCK_PROFILES = {
    "bisque-04": """
        120/40/30
        600/100/0
        1063/130/10
    """,
    "glaze-6": """
        150/60/20
        700/120/0
        1222/100/15
    """,
    "lustre-018": """
        90/30/0
        720/150/25
    """,
}
