import unittest

from hawser.canvas import check_grade
from hawser.fibres import check_fibre, house_denier, twist_of
from hawser.types import Payload, Yarn


class FibreTests(unittest.TestCase):
    def test_known_fibre(self):
        self.assertEqual(check_fibre("hemp"), "hemp")
        self.assertEqual(house_denier("manila"), 200)
        self.assertEqual(twist_of("wire"), "lang")

    def test_unknown_fibre(self):
        with self.assertRaises(ValueError):
            check_fibre("nylon")


class CanvasTests(unittest.TestCase):
    def test_known_grade(self):
        self.assertEqual(check_grade("duck-12"), "duck-12")

    def test_unknown_grade(self):
        with self.assertRaises(ValueError):
            check_grade("silk")


class YarnTests(unittest.TestCase):
    def test_rejects_blank_tag(self):
        with self.assertRaises(ValueError):
            Yarn("  ", "hemp", 100)

    def test_rejects_bad_denier(self):
        with self.assertRaises(ValueError):
            Yarn("x", "hemp", 0)

    def test_rejects_unknown_fibre(self):
        with self.assertRaises(ValueError):
            Yarn("x", "poly", 10)


class PayloadTests(unittest.TestCase):
    def test_rejects_empty(self):
        with self.assertRaises(ValueError):
            Payload(yarns=(), lay="right")

    def test_rejects_bad_lay(self):
        with self.assertRaises(ValueError):
            Payload(yarns=(Yarn("x", "hemp", 10),), lay="square")


if __name__ == "__main__":
    unittest.main()
