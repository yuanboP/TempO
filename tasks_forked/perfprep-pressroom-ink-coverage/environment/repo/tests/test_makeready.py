import unittest

from pressroom.makeready import Makeready, forge
from pressroom.profiles import profile


class MakereadyTests(unittest.TestCase):
    def setUp(self):
        self.mk = forge(profile("quarto"))

    def test_shape(self):
        self.assertEqual(len(self.mk.cell_load), 48)
        self.assertEqual(len(self.mk.cell_load[0]), 64)

    def test_plate_key(self):
        self.assertEqual(self.mk.plate_key, "quarto/133/48x64")

    def test_coverage_is_stable(self):
        cells = tuple((i, i * 3) for i in range(10))
        self.assertEqual(self.mk.coverage(cells), self.mk.coverage(cells))

    def test_coverage_clamps_at_ink_limit(self):
        cells = tuple((i % 48, i % 64) for i in range(400))
        self.assertEqual(self.mk.coverage(cells), 2.85)

    def test_coverage_wraps_out_of_range_cells(self):
        self.assertEqual(self.mk.coverage([(48, 64)]), self.mk.coverage([(0, 0)]))

    def test_reset_clears_scratch(self):
        self.mk.note("hello")
        self.mk.reset()
        self.assertEqual(self.mk.scratch, [])

    def test_requires_profile(self):
        with self.assertRaises(TypeError):
            Makeready("quarto")


if __name__ == "__main__":
    unittest.main()
