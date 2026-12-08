import unittest

from ropewalk.yarns import Yarn, UnlaidYarn


class YarnTests(unittest.TestCase):
    def test_normalizes_fiber_and_twist(self):
        y = Yarn(" Hemp ", "400", "s")
        self.assertEqual(y.fiber, "hemp")
        self.assertEqual(y.tex, 400)
        self.assertEqual(y.twist, "S")

    def test_rejects_empty_fiber(self):
        with self.assertRaises(ValueError):
            Yarn("  ", 400, "S")

    def test_rejects_non_positive_tex(self):
        with self.assertRaises(ValueError):
            Yarn("hemp", 0, "S")

    def test_rejects_unknown_twist(self):
        with self.assertRaises(ValueError):
            Yarn("hemp", 400, "Q")

    def test_unlaid_holds_yarn(self):
        y = Yarn("hemp", 400, "S")
        err = UnlaidYarn(y)
        self.assertIs(err.yarn, y)
        self.assertIn("hemp", str(err))


if __name__ == "__main__":
    unittest.main()
