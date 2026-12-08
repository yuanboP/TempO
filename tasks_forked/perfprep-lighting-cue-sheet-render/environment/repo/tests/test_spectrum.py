import unittest

from chandler.profiles import load_profile
from chandler.spectrum import TINT_NAMES, build_gamut


class SpectrumTest(unittest.TestCase):
    def test_gamut_covers_every_tint(self):
        gamut = build_gamut(load_profile("led-array"))
        self.assertEqual(sorted(gamut), sorted(TINT_NAMES))

    def test_swatch_shape(self):
        gamut = build_gamut(load_profile("tungsten-halogen"))
        swatch = gamut["rose-17"]
        self.assertEqual(swatch.family, "rose")
        self.assertEqual(swatch.step, 17)
        self.assertEqual(len(swatch.rgb), 3)
        self.assertTrue(swatch.hex.startswith("#"))
        self.assertEqual(len(swatch.hex), 7)

    def test_gain_changes_result(self):
        a = build_gamut(load_profile("led-array"))["cyan-06"]
        b = build_gamut(load_profile("arc-follow"))["cyan-06"]
        self.assertNotEqual(a.rgb, b.rgb)

    def test_deterministic(self):
        profile = load_profile("arc-follow")
        self.assertEqual(build_gamut(profile), build_gamut(profile))


if __name__ == "__main__":
    unittest.main()
