"""Berthing notices handed to each skipper on arrival."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Notice:
    """A single berthing notice."""

    call_sign: str
    berth_id: str
    pier: str
    state: str


def build_notices(harbour):
    """Return one :class:`Notice` per queued vessel, in queue order."""
    raise NotImplementedError("build_notices is not written yet")
