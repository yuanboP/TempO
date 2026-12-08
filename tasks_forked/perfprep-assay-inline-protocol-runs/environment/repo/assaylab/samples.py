"""Sample panels handed to the grading protocols."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Mapping


class MissingChannel(KeyError):
    """Raised when a panel does not carry a channel a protocol requires."""

    def __init__(self, sample_id: str, channel: str) -> None:
        super().__init__(channel)
        self.sample_id = sample_id
        self.channel = channel

    def __str__(self) -> str:  # pragma: no cover - trivial
        return "sample %s has no channel %r" % (self.sample_id, self.channel)


@dataclass(frozen=True)
class Sample:
    """One panel of instrument readings for a single physical sample."""

    sample_id: str
    channels: Mapping[str, float] = field(default_factory=dict)
    batch: str = ""

    def value(self, channel: str) -> float:
        try:
            return float(self.channels[channel])
        except KeyError:
            raise MissingChannel(self.sample_id, channel) from None

    def has(self, channel: str) -> bool:
        return channel in self.channels


def from_rows(rows: Iterable[Mapping[str, object]]) -> List[Sample]:
    """Build samples from flat mappings such as parsed CSV rows."""

    samples: List[Sample] = []
    for row in rows:
        channels: Dict[str, float] = {}
        for key, raw in row.items():
            if key in ("sample_id", "batch"):
                continue
            channels[str(key)] = float(raw)  # type: ignore[arg-type]
        samples.append(
            Sample(
                sample_id=str(row.get("sample_id", "")),
                channels=channels,
                batch=str(row.get("batch", "")),
            )
        )
    return samples


def channel_names(samples: Iterable[Sample]) -> List[str]:
    seen: Dict[str, None] = {}
    for sample in samples:
        for channel in sample.channels:
            seen.setdefault(channel, None)
    return sorted(seen)
