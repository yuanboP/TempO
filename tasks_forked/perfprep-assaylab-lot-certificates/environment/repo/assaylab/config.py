"""Lab-wide settings: acceptance windows and ladder geometry."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class MethodLimits:
    """Acceptance window for a single method."""

    low: float
    high: float

    def contains(self, value):
        return self.low <= value <= self.high


@dataclass(frozen=True)
class LabConfig:
    """Everything the bench needs to stand an analyzer up."""

    ladder_points: int = 6
    blank_offset: float = 0.02
    limits: dict = field(default_factory=dict)

    def limits_for(self, method):
        return self.limits.get(method, MethodLimits(0.0, 1.0))

    def methods(self):
        return sorted(self.limits)
