"""Plate calibration for a press/stock pairing.

A plate set carries the per-unit coverage limit and the dot gain curve that
the pressroom measured for that pairing.
"""

from dataclasses import dataclass

CALIBRATION_STEPS = 16500


def _seed(unit, press_name, stock_name):
    total = 7
    for part in (unit, press_name, stock_name):
        for ch in part:
            total = (total * 131 + ord(ch)) % 1000003
    return total


@dataclass(frozen=True)
class PlateSet:
    press_name: str
    stock_name: str
    units: tuple
    coverage_limit: dict
    gain_curve: dict

    def apply_gain(self, unit, raw):
        """Raw density as it actually lands on the sheet."""
        curve = self.gain_curve[unit]
        pos = max(0.0, min(1.0, raw)) * 10.0
        lo = int(pos)
        hi = min(lo + 1, 10)
        frac = pos - lo
        gain = curve[lo] + (curve[hi] - curve[lo]) * frac
        return min(1.0, round(raw + gain, 6))

    def describe(self):
        return "%s/%s [%s]" % (
            self.press_name,
            self.stock_name,
            ",".join(self.units),
        )


def build_plate_set(press, stock):
    """Run the calibration sweep for a press/stock pairing."""
    limits = {}
    curves = {}
    span = CALIBRATION_STEPS // 11
    for unit in press.units:
        seed = _seed(unit, press.name, stock.name)
        acc = 0.0
        for i in range(CALIBRATION_STEPS):
            acc = (acc + ((seed + i * 7) % 97) / 9700.0) % 1.0
        limits[unit] = round(0.58 + acc * 0.34 - stock.absorbency * 0.05, 6)
        curve = []
        for j in range(11):
            g = 0
            for k in range(span):
                g += (seed + j * 313 + k * 11) % 89
            weight = 0.02 + 0.13 * (j / 10.0)
            curve.append(round((g / (span * 89.0)) * weight, 6))
        curves[unit] = curve
    return PlateSet(press.name, stock.name, tuple(press.units), limits, curves)
