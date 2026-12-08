"""A session groups the runs taken against one profile."""

from .calibration import build_curve
from .runs import Run


class Session:
    def __init__(self, profile):
        self.profile = profile
        self.runs = []
        self._curve = build_curve(profile)

    def add(self, readings):
        run = Run(self.profile, readings)
        self.runs.append(run)
        return run

    def pooled_levels(self):
        out = []
        for run in self.runs:
            out.extend(round(self._curve.value(raw), 4) for raw in run.readings)
        return out

    def pooled_peak(self):
        pooled = self.pooled_levels()
        return max(pooled) if pooled else None
