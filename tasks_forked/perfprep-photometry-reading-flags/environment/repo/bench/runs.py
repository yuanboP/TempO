"""A run is one profile plus the raw readings taken under it."""

from .calibration import build_curve


class Run:
    """The readings collected in one pass of the bench."""

    def __init__(self, profile, readings):
        self.profile = profile
        self.readings = list(readings)
        self._curve = build_curve(profile)

    def __len__(self):
        return len(self.readings)

    def levels(self):
        return [round(self._curve.value(raw), 4) for raw in self.readings]

    def peak(self):
        return round(max(self._curve.value(raw) for raw in self.readings), 4)

    def floor(self):
        return round(min(self._curve.value(raw) for raw in self.readings), 4)

    def span(self):
        values = [self._curve.value(raw) for raw in self.readings]
        return round(max(values) - min(values), 4)

    def drift_mean(self):
        target = self.profile.target
        values = [self._curve.value(raw) - target for raw in self.readings]
        return round(sum(values) / len(values), 4)
