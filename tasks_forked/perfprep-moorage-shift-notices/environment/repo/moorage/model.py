"""Records the harbour office keeps."""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple


def canonical(registration: str) -> str:
    """The comparison form of a registration.

    Skippers write registrations with spaces, hyphens and whatever case they
    feel like; the office compares them stripped and upper.
    """
    return "".join(ch for ch in registration.upper() if ch.isalnum())


@dataclass(frozen=True)
class Berth:
    """A vessel currently sitting in a slip."""

    slip: str
    registration: str
    aliases: Tuple[str, ...] = ()
    draft_m: float = 1.0


@dataclass(frozen=True)
class ManifestEntry:
    """A line of the tide's manifest: who is expected, and where."""

    registration: str
    slip: str
    draft_m: float = 1.0


@dataclass(frozen=True)
class Reservation:
    """A slip held back for a registration that has not arrived yet."""

    registration: str
    slip: str


@dataclass
class Marina:
    name: str
    berths: List[Berth] = field(default_factory=list)
    reservations: List[Reservation] = field(default_factory=list)
    soundings_m: dict = field(default_factory=dict)

    def sounding(self, slip: str) -> Optional[float]:
        return self.soundings_m.get(slip)
