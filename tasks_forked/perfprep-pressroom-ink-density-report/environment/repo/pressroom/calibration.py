"""Tone curve compilation for a press/stock pairing."""

from . import presses, stock

STEPS = 101


class ToneCurve:
    def __init__(self, press_id, stock_code, points):
        self.press_id = press_id
        self.stock_code = stock_code
        self.points = tuple(points)

    def at(self, value):
        v = max(0.0, min(1.0, float(value)))
        return self.points[int(round(v * (STEPS - 1)))]

    def __repr__(self):
        return "ToneCurve(%r, %r)" % (self.press_id, self.stock_code)


def compile_curve(press_id, stock_code):
    machine = presses.spec(press_id)
    sheet = stock.grade(stock_code)
    points = []
    for step in range(STEPS):
        v = step / float(STEPS - 1)
        gain = machine["gain"] * 4.0 * v * (1.0 - v)
        soak = sheet["absorbency"] * (v ** 1.5) * 0.10
        spread = 0.0
        for unit in range(1, machine["units"] + 1):
            spread += (gain / unit) * (1.0 - sheet["whiteness"]) * 0.05
        points.append(round(min(1.0, v + gain * 0.5 + soak + spread), 6))
    return ToneCurve(press_id, stock_code, points)
