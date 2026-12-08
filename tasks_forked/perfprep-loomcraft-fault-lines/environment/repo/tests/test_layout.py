import unittest

from tests.fixtures import small_layout

from loomcraft import canonical_unit, BadUnit


class CanonicalUnitTest(unittest.TestCase):
    def test_folds_aliases(self):
        self.assertEqual(canonical_unit("Newtons"), "N")
        self.assertEqual(canonical_unit(" celsius "), "degC")
        self.assertEqual(canonical_unit("revs/min"), "rpm")
        self.assertEqual(canonical_unit("metres per min"), "m/min")

    def test_blank_is_blank(self):
        self.assertEqual(canonical_unit(""), "")
        self.assertEqual(canonical_unit(None), "")

    def test_rejects_nonsense(self):
        self.assertRaises(BadUnit, canonical_unit, "furlongs")


class LayoutTest(unittest.TestCase):
    def test_ordered_by_offset(self):
        labels = [slot.label for slot in small_layout().ordered()]
        self.assertEqual(labels[0], "warp_tension")
        self.assertEqual(labels[-1], "cloth_temp")

    def test_width(self):
        self.assertEqual(small_layout().width(), 5)


if __name__ == "__main__":
    unittest.main()
