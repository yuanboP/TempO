import unittest

from dyehouse.cloth import Bolt
from dyehouse.errors import IncompatibleLiquor
from dyehouse.recipes import INDIGO, MADDER
from dyehouse.shades import of as shade_of
from dyehouse.vats import Vat, raise_vat


class VatTests(unittest.TestCase):
    def test_raise_stands_a_charged_vat(self):
        vat = raise_vat(INDIGO)
        self.assertIsInstance(vat, Vat)
        self.assertEqual(vat.liquor, INDIGO)
        self.assertGreater(vat.firebox_id, 0)

    def test_each_raised_vat_has_its_own_firebox(self):
        first = raise_vat(INDIGO)
        second = raise_vat(INDIGO)
        self.assertNotEqual(first.firebox_id, second.firebox_id)

    def test_dip_writes_the_shade(self):
        vat = raise_vat(MADDER)
        dyed = vat.dip(Bolt("wool", 6), 40)
        self.assertEqual(dyed.shade, shade_of(MADDER, "wool"))
        self.assertEqual(dyed.liquor_key, MADDER.key())
        self.assertEqual(dyed.minutes, 40)
        self.assertEqual(vat.passes, 1)

    def test_swatch_matches_dip_shade(self):
        vat = raise_vat(INDIGO)
        card = vat.swatch("silk")
        dyed = vat.dip(Bolt("silk", 2), 15)
        self.assertEqual(card.shade, dyed.shade)
        self.assertEqual(card.liquor_key, INDIGO.key())

    def test_tint_on_a_standing_vat(self):
        vat = raise_vat(INDIGO)
        lot = vat.tint("silk", 3)
        self.assertEqual(lot.fibre, "silk")
        self.assertEqual(lot.metres, 3)
        self.assertEqual(lot.shade, vat.swatch("silk").shade)
        self.assertEqual(lot.liquor_key, INDIGO.key())

    def test_tint_rejects_empty_length(self):
        vat = raise_vat(INDIGO)
        with self.assertRaises(ValueError):
            vat.tint("silk", 0)
        with self.assertRaises(ValueError):
            vat.tint("silk", -2)

    def test_bare_madder_is_refused(self):
        vat = raise_vat(type(MADDER)("madder", "none", 15, 80))
        with self.assertRaises(IncompatibleLiquor):
            vat.swatch("wool")


if __name__ == "__main__":
    unittest.main()
