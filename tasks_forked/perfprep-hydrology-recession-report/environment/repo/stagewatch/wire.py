
"""Frame layer that sits between the archive and the telemetry backend."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Frame:
    """A request for one gauge over one window."""

    gauge_id: str
    window: tuple


@dataclass(frozen=True)
class Reply:
    """The samples that came back for a frame."""

    gauge_id: str
    samples: tuple


class GaugeLink:
    """Carries frames out to the telemetry backend and hands back replies."""

    def __init__(self, backend):
        self._backend = backend
        self.traversals = 0

    def exchange(self, frames):
        frames = list(frames)
        self.traversals += 1
        return [
            Reply(frame.gauge_id, self._backend.rows(frame.gauge_id, frame.window))
            for frame in frames
        ]
