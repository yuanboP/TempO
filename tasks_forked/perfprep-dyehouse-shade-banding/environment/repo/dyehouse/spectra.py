"""Reflectance and colour maths for the dye house."""

import math

WAVELENGTHS = tuple(range(400, 701, 10))

ILLUMINANTS = {
    "D65": 6504.0,
    "D50": 5003.0,
    "A": 2856.0,
    "TL84": 4100.0,
}

_C1 = 3.7418e-16
_C2 = 1.4388e-2
_BANDS = 64


def _emission(temperature, nanometres):
    """Return the spectral power of a black body at *nanometres*."""
    metres = nanometres * 1e-9
    return (_C1 / metres ** 5) / (math.exp(_C2 / (metres * temperature)) - 1.0)


def _lobe(x, amplitude, centre, left, right):
    spread = left if x < centre else right
    return amplitude * math.exp(-0.5 * ((x - centre) / spread) ** 2)


def _observer(nanometres):
    """Return the standard observer response at *nanometres*."""
    x = (_lobe(nanometres, 1.056, 599.8, 37.9, 31.0)
         + _lobe(nanometres, 0.362, 442.0, 16.0, 26.7)
         - _lobe(nanometres, 0.065, 501.1, 20.4, 26.2))
    y = (_lobe(nanometres, 0.821, 568.8, 46.9, 40.5)
         + _lobe(nanometres, 0.286, 530.9, 16.3, 31.1))
    z = (_lobe(nanometres, 1.217, 437.0, 11.8, 36.0)
         + _lobe(nanometres, 0.681, 459.0, 26.0, 13.8))
    return x, y, z


def build_basis(illuminant):
    """Return the per-wavelength XYZ weights for *illuminant*."""
    temperature = ILLUMINANTS[illuminant]
    rows = []
    for centre in WAVELENGTHS:
        acc_x = acc_y = acc_z = 0.0
        for step in range(_BANDS):
            nanometres = centre - 5.0 + step * (10.0 / _BANDS)
            power = _emission(temperature, nanometres)
            ox, oy, oz = _observer(nanometres)
            acc_x += power * ox
            acc_y += power * oy
            acc_z += power * oz
        rows.append((acc_x / _BANDS, acc_y / _BANDS, acc_z / _BANDS))
    scale = 100.0 / sum(row[1] for row in rows)
    return tuple(tuple(value * scale for value in row) for row in rows)


class Bench:
    """A measuring bench set up for one illuminant."""

    def __init__(self, illuminant):
        self.illuminant = illuminant
        self.basis = build_basis(illuminant)
        self.white = self.tristimulus([1.0] * len(WAVELENGTHS))

    def tristimulus(self, reflectance):
        """Return the XYZ of a reflectance curve read on this bench."""
        acc_x = acc_y = acc_z = 0.0
        for value, (wx, wy, wz) in zip(reflectance, self.basis):
            acc_x += value * wx
            acc_y += value * wy
            acc_z += value * wz
        return acc_x, acc_y, acc_z

    def lab(self, reflectance):
        """Return the Lab triple of a reflectance curve read on this bench."""
        x, y, z = self.tristimulus(reflectance)
        wx, wy, wz = self.white
        fx, fy, fz = _fold(x / wx), _fold(y / wy), _fold(z / wz)
        return 116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz)

    def delta_e(self, first, second):
        """Return the distance between two Lab triples."""
        return math.sqrt(sum((a - b) ** 2 for a, b in zip(first, second)))

    def __repr__(self):
        return "Bench(%r)" % (self.illuminant,)


def _fold(ratio):
    if ratio > 216.0 / 24389.0:
        return ratio ** (1.0 / 3.0)
    return (841.0 / 108.0) * ratio + 4.0 / 29.0
