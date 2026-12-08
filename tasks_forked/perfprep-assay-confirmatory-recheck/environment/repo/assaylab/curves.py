"""Calibration curves compiled from a bench calibrator set."""

from . import standards

_REFINEMENTS = 6


class Curve(object):
    """A straight calibration line for one analyte."""

    __slots__ = ("analyte", "slope", "intercept", "floor")

    def __init__(self, analyte, slope, intercept, floor=0.0):
        self.analyte = analyte
        self.slope = slope
        self.intercept = intercept
        self.floor = floor

    def concentration(self, signal):
        """Read a raw signal back as a concentration."""
        if self.slope == 0.0:
            return self.floor
        value = (signal - self.intercept) / self.slope
        return value if value > self.floor else self.floor

    def signal(self, concentration):
        """The signal a given concentration would produce."""
        return self.intercept + self.slope * concentration

    def __repr__(self):
        return "Curve(%r, slope=%.6f, intercept=%.6f)" % (
            self.analyte,
            self.slope,
            self.intercept,
        )


def _fit(pairs):
    weights = [1.0] * len(pairs)
    slope = 0.0
    intercept = 0.0
    for _pass in range(_REFINEMENTS):
        total = sum(weights)
        if total <= 0.0:
            break
        mean_x = sum(w * x for w, (x, _y) in zip(weights, pairs)) / total
        mean_y = sum(w * y for w, (_x, y) in zip(weights, pairs)) / total
        numerator = sum(w * (x - mean_x) * (y - mean_y) for w, (x, y) in zip(weights, pairs))
        denominator = sum(w * (x - mean_x) ** 2 for w, (x, _y) in zip(weights, pairs))
        if denominator == 0.0:
            break
        slope = numerator / denominator
        intercept = mean_y - slope * mean_x
        residuals = [abs(y - (slope * x + intercept)) for (x, y) in pairs]
        scale = max(residuals)
        if scale <= 0.0:
            break
        weights = [1.0 / (1.0 + (r / scale) ** 2) for r in residuals]
    return slope, intercept


def compile_curves(bench_id):
    """Compile one calibration curve per analyte held by a bench."""
    grouped = {}
    for point in standards.raw_points(bench_id):
        grouped.setdefault(point["analyte"], []).append((point["level"], point["signal"]))
    compiled = {}
    for analyte, pairs in sorted(grouped.items()):
        slope, intercept = _fit(pairs)
        compiled[analyte] = Curve(analyte, slope, intercept)
    return compiled


def curve_table(compiled):
    """Flatten compiled curves into rows for display."""
    return [
        {"analyte": analyte, "slope": curve.slope, "intercept": curve.intercept}
        for analyte, curve in sorted(compiled.items())
    ]
