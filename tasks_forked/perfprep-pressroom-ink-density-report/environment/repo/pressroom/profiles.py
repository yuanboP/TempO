"""Tone curve lookup for a planning run."""

from . import calibration


class ProfileStore:
    def __init__(self):
        self._curves = {}

    def resolve(self, press_id, stock_code):
        key = (press_id, stock_code)
        curve = self._curves.get(key)
        if curve is None:
            curve = calibration.compile_curve(press_id, stock_code)
            self._curves[key] = curve
        return curve

    def loaded(self):
        return sorted(self._curves)


def curve_for(press_id, stock_code):
    """Return the tone curve for a press and a stock grade."""
    return ProfileStore().resolve(press_id, stock_code)
