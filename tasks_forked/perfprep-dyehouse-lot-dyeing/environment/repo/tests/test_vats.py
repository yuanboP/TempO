import unittest

from dyehouse import vats
from dyehouse.errors import BathRetired, FibreFault, UnknownShade
from dyehouse.skeins import Skein


class ChargeTests(unittest.TestCase):
    def test_key_and_strength(self):
        vat = vats.charge_vat("indigo/3/alum")
        self.assertEqual(vat.key, "indigo/3/alum")
        self.assertGreater(vat.liquor, 0.0)
        self.assertEqual(vat.shade, "indigo")
        self.assertEqual(vat.depth, 3)

    def test_litres_dilute(self):
        strong = vats.charge_vat("madder/2/alum", 20.0)
        weak = vats.charge_vat("madder/2/alum", 80.0)
        self.assertGreater(strong.liquor, weak.liquor)

    def test_mordant_pulls(self):
        alum = vats.charge_vat("weld/2/alum")
        iron = vats.charge_vat("weld/2/iron")
        self.assertGreater(alum.liquor, iron.liquor)

    def test_unknown_shade(self):
        with self.assertRaises(UnknownShade):
            vats.charge_vat("chartreuse/2/alum")


class ImmerseTests(unittest.TestCase):
    def setUp(self):
        self.vat = vats.charge_vat("indigo/3/alum")

    def test_uptake_scales_with_grams(self):
        light = self.vat.sample(Skein("a", "merino", 50))
        heavy = self.vat.sample(Skein("b", "merino", 100))
        self.assertAlmostEqual(heavy, light * 2, places=3)

    def test_affinity_ordering(self):
        silk = self.vat.sample(Skein("s", "silk", 50))
        cotton = self.vat.sample(Skein("c", "cotton", 50))
        self.assertGreater(silk, cotton)

    def test_immerse_records(self):
        dyed = self.vat.immerse(Skein("x1", "alpaca", 60))
        self.assertEqual(dyed.skein_id, "x1")
        self.assertEqual(dyed.shade, "indigo")
        self.assertEqual(self.vat.immersions, 1)

    def test_sample_does_not_count(self):
        self.vat.sample(Skein("x2", "merino", 60))
        self.assertEqual(self.vat.immersions, 0)

    def test_unknown_fibre(self):
        with self.assertRaises(FibreFault):
            self.vat.immerse(Skein("x3", "nylon", 60))

    def test_incompatible_pairing(self):
        iron = vats.charge_vat("logwood/4/iron")
        with self.assertRaises(FibreFault):
            iron.immerse(Skein("x4", "silk", 60))

    def test_rinse_loses_colour(self):
        dyed = self.vat.immerse(Skein("x5", "merino", 80))
        rinsed = self.vat.rinse(dyed)
        self.assertLess(rinsed.uptake, dyed.uptake)

    def test_strip_bares(self):
        dyed = self.vat.immerse(Skein("x6", "merino", 80))
        self.assertEqual(self.vat.strip(dyed).shade, "bare")

    def test_drained(self):
        self.vat.drain()
        with self.assertRaises(BathRetired):
            self.vat.immerse(Skein("x7", "merino", 80))


if __name__ == "__main__":
    unittest.main()
