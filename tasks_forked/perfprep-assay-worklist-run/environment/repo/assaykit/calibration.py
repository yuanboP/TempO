"""Response curves for the profiles the bench knows how to read."""

from dataclasses import dataclass

CURVE_POINTS = 96
SETTLE_PASSES = 8

PROFILES = {
    "serum-basic": {
        "blank": 0.05,
        "gain": 2.4,
        "curvature": -0.011,
        "step": 0.25,
        "alert": 18.0,
    },
    "serum-wide": {
        "blank": 0.08,
        "gain": 1.6,
        "curvature": -0.004,
        "step": 0.5,
        "alert": 40.0,
    },
    "urine-basic": {
        "blank": 0.02,
        "gain": 3.1,
        "curvature": -0.02,
        "step": 0.15,
        "alert": 11.0,
    },
}


class CalibrationError(ValueError):
    """Raised when a profile has no published response curve."""


@dataclass(frozen=True)
class Calibration:
    """A settled response curve, ordered by signal."""

    profile: str
    blank: float
    alert: float
    curve: tuple

    @property
    def top_signal(self):
        return self.curve[-1][0]

    def concentration(self, signal):
        """Interpolate a concentration for a raw signal."""
        points = self.curve
        if signal <= points[0][0]:
            return points[0][1]
        if signal >= points[-1][0]:
            return points[-1][1]
        low, high = 0, len(points) - 1
        while high - low > 1:
            mid = (low + high) // 2
            if points[mid][0] <= signal:
                low = mid
            else:
                high = mid
        s0, c0 = points[low]
        s1, c1 = points[high]
        if s1 == s0:
            return c0
        return c0 + (c1 - c0) * (signal - s0) / (s1 - s0)


def build_calibration(profile):
    """Settle the response curve for ``profile``."""
    spec = PROFILES.get(profile)
    if spec is None:
        raise CalibrationError("no published curve for profile %r" % (profile,))
    blank = spec["blank"]
    gain = spec["gain"]
    curvature = spec["curvature"]
    step = spec["step"]
    points = []
    for index in range(CURVE_POINTS):
        conc = index * step
        target = blank + gain * conc + curvature * conc * conc
        signal = blank
        for _ in range(SETTLE_PASSES):
            signal = signal + (target - signal) / 2.0
        points.append((round(signal, 6), round(conc, 6)))
    points.sort()
    return Calibration(profile, blank, spec["alert"], tuple(points))
