import unittest

from dyehouse.spectra import Bench, ILLUMINANTS, WAVELENGTHS, build_basis

from .helpers import curve


class BasisTests(unittest.TestCase):

    def test_length(self):
        basis = build_basis("D65")
        self.assertEqual(len(basis), len(WAVELENGTHS))
        self.assertEqual(len(basis[0]), 3)

    def test_normalised(self):
        for name in ILLUMINANTS:
            total = sum(row[1] for row in build_basis(name))
            self.assertAlmostEqual(total, 100.0, places=6)


class BenchTests(unittest.TestCase):

    def test_white_is_neutral(self):
        bench = Bench("D65")
        lightness, a, b = bench.lab([1.0] * len(WAVELENGTHS))
        self.assertAlmostEqual(lightness, 100.0, places=6)
        self.assertAlmostEqual(a, 0.0, places=6)
        self.assertAlmostEqual(b, 0.0, places=6)

    def test_delta_e_is_symmetric(self):
        bench = Bench("A")
        first = bench.lab(curve(1))
        second = bench.lab(curve(9))
        self.assertAlmostEqual(bench.delta_e(first, second),
                               bench.delta_e(second, first), places=9)
        self.assertGreater(bench.delta_e(first, second), 0.0)

    def test_darker_curve_is_darker(self):
        bench = Bench("D65")
        pale = bench.lab([0.6] * len(WAVELENGTHS))
        deep = bench.lab([0.2] * len(WAVELENGTHS))
        self.assertGreater(pale[0], deep[0])


if __name__ == "__main__":
    unittest.main()
