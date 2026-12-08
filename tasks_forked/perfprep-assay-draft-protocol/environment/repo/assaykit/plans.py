"""Immutable shapes produced by the compiler and consumed by the runner."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Step:
    kind: str
    seconds: float
    offset: float = 0.0
    reagent: str = ""
    volume: float = 0.0
    potency: float = 1.0
    channel: str = ""
    wavelength: float = 0.0
    celsius: float = 0.0
    cycles: int = 0

    def at(self, offset):
        return replace(self, offset=round(offset, 3))

    def describe(self):
        if self.kind == "temper":
            return "%07.1fs temper to %.1fC" % (self.offset, self.celsius)
        if self.kind == "dose":
            return "%07.1fs dose %s %.1fuL" % (self.offset, self.reagent, self.volume)
        if self.kind == "incubate":
            return "%07.1fs incubate %.1fs" % (self.offset, self.seconds)
        if self.kind == "rinse":
            return "%07.1fs rinse x%d" % (self.offset, self.cycles)
        return "%07.1fs read %s @%.0fnm" % (self.offset, self.channel, self.wavelength)


@dataclass(frozen=True)
class Plan:
    name: str
    steps: tuple
    duration: float
    channels: tuple
    doses: tuple

    def outline(self):
        return tuple(step.describe() for step in self.steps)


@dataclass(frozen=True)
class Reading:
    channel: str
    offset: float
    value: float


@dataclass(frozen=True)
class Result:
    protocol: str
    readings: tuple
    duration: float

    def by_channel(self):
        out = {}
        for reading in self.readings:
            out.setdefault(reading.channel, []).append(reading.value)
        return {key: tuple(value) for key, value in out.items()}
