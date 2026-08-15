"""Asset and animation records."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Asset:
    kind: str
    name: str
    payload: bytes


@dataclass
class Animation:
    name: str
    frames: list = field(default_factory=list)

    def add_frame(self, payload):
        index = len(self.frames)
        frame = Asset("frame", "%s/%04d" % (self.name, index), payload)
        self.frames.append(frame)
        return frame
