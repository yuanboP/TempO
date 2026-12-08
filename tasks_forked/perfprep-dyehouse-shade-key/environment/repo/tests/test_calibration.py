import unittest

from dyehouse.calibration import (
    CURVE_RESOLUTION,
    blend_index,
    build_bundle,
    retint,
    shade_key,
)
from dyehouse.recipes import Lot, default_catalog


class CalibrationTests(unittest.TestCase):
    def setUp(self):
        self.catalog = default_catalog()

    def test_curve_has_fixed_resolution(self):
        bundle = build_bundle(self.catalog.recipe("R-100"))
        self.assertEqual(len(bundle.curve), CURVE_RESOLUTION)
        self.assertEqual(len(bundle.anchors), 12)

    def test_build_is_deterministic(self):
        a = build_bundle(self.catalog.recipe("R-260"))
        b = build_bundle(self.catalog.recipe("R-260"))
        self.assertEqual(a, b)

    def test_retint_zero_is_identity(self):
        bundle = build_bundle(self.catalog.recipe("R-205"))
        self.assertIs(retint(bundle, 0), bundle)

    def test_retint_shifts_curve(self):
        bundle = build_bundle(self.catalog.recipe("R-205"))
        shifted = retint(bundle, 4)
        self.assertEqual(shifted.tint, 4)
        self.assertAlmostEqual(shifted.curve[0] - bundle.curve[0], 0.04, places=6)

    def test_shade_key_shape(self):
        bundle = retint(build_bundle(self.catalog.recipe("R-380")), -3)
        key = shade_key(bundle)
        code, tail = key.split("-")
        self.assertEqual(code, "TYRN")
        self.assertEqual(len(tail), 5)
        self.assertTrue(tail[0].isalpha())
        self.assertEqual(int(tail[1:]), blend_index(bundle))

    def test_tint_changes_key(self):
        base = build_bundle(self.catalog.recipe("R-140"))
        self.assertNotEqual(shade_key(base), shade_key(retint(base, 7)))

    def test_lot_record(self):
        lot = Lot("L-1", "R-100", 300, 2, "silk")
        self.assertEqual(lot.recipe_id, "R-100")


if __name__ == "__main__":
    unittest.main()
