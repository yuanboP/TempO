"""Serial transport for the instruments hanging off the bench bus.

An instrument stays quiet until the vendor greeting exchange has been walked
end to end; only then will it report the capability profile that everything
else in the package reads.
"""

from dataclasses import dataclass


class UnknownInstrument(LookupError):
    """Raised when a code does not match anything wired to the bus."""


@dataclass(frozen=True)
class Profile:
    """What an instrument reports about itself once it is talking."""

    code: str
    channels: int
    dwell_ms: int
    reagents: tuple
    greeting_token: int


# code -> (channels, dwell_ms, reagents)
_BUS_MAP = {
    "AA-114": (4, 90, ("nitric", "lanthanum")),
    "AA-118": (4, 105, ("nitric", "lanthanum", "cesium")),
    "IC-220": (3, 140, ("carbonate", "bicarbonate")),
    "IC-224": (6, 75, ("carbonate",)),
    "GC-330": (2, 260, ("helium", "methanol")),
    "GC-336": (2, 240, ("helium",)),
    "UV-401": (8, 40, ("blank",)),
}

_GREETING_ROUNDS = 260


def _walk_greeting(seed):
    """Step the vendor greeting exchange to its final token."""
    token = 0x9E3779B1 ^ (seed & 0xFFFFFFFF)
    for _ in range(_GREETING_ROUNDS * 37):
        token = (token * 1103515245 + 12345) & 0xFFFFFFFF
    return token


def perform_handshake(code):
    """Bring an instrument up and read back the profile it reports."""
    entry = _BUS_MAP.get(code)
    if entry is None:
        raise UnknownInstrument(code)
    channels, dwell_ms, reagents = entry
    token = _walk_greeting(sum(ord(char) for char in code))
    return Profile(
        code=code,
        channels=channels,
        dwell_ms=dwell_ms,
        reagents=reagents,
        greeting_token=token,
    )


@dataclass(frozen=True)
class InstrumentLink:
    """A live line to one instrument."""

    code: str
    profile: Profile

    def is_ready(self):
        return self.profile.greeting_token != 0

    def slot_labels(self):
        return tuple(
            "%s:%d" % (self.code, index + 1) for index in range(self.profile.channels)
        )


def open_link(code):
    """Open a line to ``code`` and hold onto what it reports."""
    return InstrumentLink(code=code, profile=perform_handshake(code))


def wired_codes():
    """Every instrument code the bus map knows about."""
    return sorted(_BUS_MAP)
