"""Framed transport to a valve manifold."""

from .manifolds import MIN_FIRMWARE

CALIBRATION_ROUNDS = 4096
_MIX = 2654435761


class HandshakeError(RuntimeError):
    """The manifold refused, or was never asked for, a calibration frame."""


class TapError(IndexError):
    """The manifold has no such tap."""


def negotiate(manifold):
    """Exchange the calibration frame a manifold wants before it takes traffic."""
    if manifold.firmware < MIN_FIRMWARE:
        raise HandshakeError(
            "manifold %s runs firmware %d" % (manifold.manifold_id, manifold.firmware)
        )
    seed = 0
    for char in manifold.address:
        seed = (seed * 131 + ord(char)) & 0xFFFFFFFF
    digest = seed
    for round_no in range(CALIBRATION_ROUNDS):
        digest = (digest * 33 + seed + round_no) & 0xFFFFFFFF
    return {
        "manifold": manifold.manifold_id,
        "token": digest,
        "taps": manifold.taps,
    }


class ValveLink:
    """A calibrated conversation with one manifold."""

    def __init__(self, manifold):
        self.manifold = manifold
        self._session = None
        self._driven = {}

    def open(self):
        if self._session is None:
            self._session = negotiate(self.manifold)
        return self

    @property
    def token(self):
        self._require()
        return self._session["token"]

    def _require(self):
        if self._session is None:
            raise HandshakeError("link to %s is not open" % self.manifold.manifold_id)

    def _check(self, tap):
        if not 1 <= tap <= self._session["taps"]:
            raise TapError(tap)

    def _resting(self, tap):
        return ((self._session["token"] >> 7) + tap * 13) % 101

    def sample(self, tap):
        """Current moisture at *tap*, 0-100."""
        self._require()
        self._check(tap)
        return (self._session["token"] ^ (tap * _MIX)) % 101

    def position(self, tap):
        """Current valve position at *tap*, 0-100."""
        self._require()
        self._check(tap)
        return self._driven.get(tap, self._resting(tap))

    def drive(self, tap, position):
        """Move the valve at *tap* to *position*."""
        self._require()
        self._check(tap)
        if not 0 <= position <= 100:
            raise ValueError(position)
        self._driven[tap] = position
        return position

    def settle(self):
        """Let queued frames drain."""
        self._require()
        return len(self._driven)

    def close(self):
        self._session = None
        self._driven.clear()


def connect(manifold):
    """Open a link to *manifold*."""
    return ValveLink(manifold).open()
