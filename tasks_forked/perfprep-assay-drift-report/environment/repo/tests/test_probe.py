import unittest

from assay.bank import InstrumentBank
from assay.bench import inspect
from assay.probe import describe, read_absorbance, window_centre, window_label
from assay.specimens import Specimen


class ProbeTest(unittest.TestCase):
    def test_labels(self):
        specimen = Specimen("sp-9", "nir", 0.8, 0.8)
        self.assertEqual(window_label(specimen), "Near IR 730 nm")
        self.assertEqual(window_centre(specimen), 730.0)

    def test_read_absorbance(self):
        specimen = Specimen("sp-9", "nir", 0.8, 0.8)
        self.assertAlmostEqual(read_absorbance(specimen, InstrumentBank()), 0.8, places=2)

    def test_describe(self):
        specimen = Specimen("sp-9", "uv", 0.5, 0.5)
        self.assertTrue(describe(specimen, InstrumentBank()).startswith("sp-9  UV 280 nm  A="))

    def test_inspect(self):
        self.assertIn("Visible 450 nm", inspect("sp-2", "vis", 1.0))


if __name__ == "__main__":
    unittest.main()
