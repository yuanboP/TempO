import unittest

from dyehouse import blending, recipes, vats


def card(code, seed):
    grams = [((seed * (i + 3)) % 11) * 0.5 for i in range(len(recipes.CHANNELS))]
    return recipes.Recipe(code, grams)


class BlendingTests(unittest.TestCase):
    def test_blend_into_is_additive(self):
        vat = vats.charge_vat(16)
        r = card("A1", 2)
        blending.blend_into(vat, r)
        once = vat.reading()
        blending.blend_into(vat, r)
        self.assertAlmostEqual(vat.reading(), once * 2, places=9)

    def test_reset_clears_bath(self):
        vat = vats.charge_vat(16)
        blending.blend_into(vat, card("A2", 5))
        vat.reset()
        self.assertEqual(vat.reading(), 0.0)

    def test_sample_shade_matches_manual_blend(self):
        r = card("A3", 7)
        vat = vats.charge_vat(16)
        blending.blend_into(vat, r)
        self.assertAlmostEqual(blending.sample_shade(r, 16), vat.reading(), places=12)

    def test_card_roundtrip(self):
        r = card("A4", 4)
        self.assertEqual(recipes.from_card(recipes.to_card(r)), r)


if __name__ == "__main__":
    unittest.main()
