"""Ceiling rules over a run of frames."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Threshold:
    label: str
    ceiling: float
    note: str = ""


@dataclass(frozen=True)
class Breach:
    stamp: int
    label: str
    value: float
    ceiling: float
    note: str = ""


class RuleSet:
    """A bundle of thresholds bound to one layout."""

    def __init__(self, layout, thresholds):
        self.layout = layout
        self.thresholds = tuple(thresholds)
        self._bound = []
        for threshold in self.thresholds:
            spec = layout.spec_for(threshold.label)
            slot = None if spec is None else layout.slot_for(threshold.label)
            name = threshold.label if spec is None else spec.name
            self._bound.append((threshold, slot, name))

    def unbound(self):
        """Labels no channel of the layout answers to."""
        return tuple(name for threshold, slot, name in self._bound if slot is None)

    def breaches(self, frames):
        found = []
        for frame in frames:
            if frame.suspect():
                continue
            for threshold, slot, name in self._bound:
                if slot is None or slot >= len(frame.values):
                    continue
                value = frame.values[slot]
                if value is None or value <= threshold.ceiling:
                    continue
                found.append(Breach(frame.stamp, name, value, threshold.ceiling, threshold.note))
        return found
